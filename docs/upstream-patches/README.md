# Validated upstream patches for `f469-disco`

Three security-hardening patches for the `f469-disco` submodule, ported from the
SOURCE repo (`/home/oc2/tab5-esp`, tree `tab5/`) and validated against this
repo's unix harness. They close triage gaps **G8** (secp256k1 hardening),
**G9** (uhashlib pbkdf2 argument validation) and **G10** (bcur short-payload
decode). The fixes belong upstream (the f469-disco project), so they ship here
as patch files + this documentation — **they are NOT applied in the committed
state**: the submodule worktrees are clean, the submodule pointer is unchanged,
and `make test` is green (138 tests OK) without them.

Validated 2026-12-09 against:

- `f469-disco` @ `dfe122d` (v1.3.1-34-gdfe122d), worktree clean
- nested submodule `f469-disco/usermods/secp256k1` (secp256k1-embedded,
  branch `micropython-upgrade`) @ `4babb3f`, worktree clean
- `bin/micropython_unix` rebuilt via `make unix` for every state change
  (the binary and `src/git_info.py` are git-ignored)

## Submodule topology (matters for applying)

- `usermods/uhashlib/` and `libs/common/` are **regular tracked directories**
  of `f469-disco` → their patches apply at the `f469-disco` level.
- `usermods/secp256k1/` is a **nested git submodule** (see
  `f469-disco/.gitmodules`, url `https://github.com/miketlk/secp256k1-embedded.git`)
  → the secp256k1 patch applies **inside the nested repo**. Upstream flow:
  commit it in secp256k1-embedded, then bump the `f469-disco` gitlink. The
  uhashlib/bcur patches commit directly in f469-disco.

## How to apply

All patches use git's default strip level (`-p1`; no adjustment needed).
Note: `git -C <dir> apply <path>` resolves `<path>` relative to `<dir>`, hence
the `../docs` / `../../../docs` prefixes below.

From the main repo root:

```sh
git -C f469-disco apply ../docs/upstream-patches/uhashlib-pbkdf2-validation.patch
git -C f469-disco apply ../docs/upstream-patches/bcur-short-payload.patch
git -C f469-disco/usermods/secp256k1 apply ../../../docs/upstream-patches/secp256k1-pedersen-validation.patch
```

Or from inside `f469-disco`: `git apply ../docs/upstream-patches/<file>.patch`;
from inside `f469-disco/usermods/secp256k1`:
`git apply ../../../docs/upstream-patches/secp256k1-pedersen-validation.patch`.

Dry-run before applying (all verified OK against the pristine trees on
2026-12-09 — see "Patch files" below):

```sh
git -C f469-disco apply --check ../docs/upstream-patches/uhashlib-pbkdf2-validation.patch
git -C f469-disco apply --check ../docs/upstream-patches/bcur-short-payload.patch
git -C f469-disco/usermods/secp256k1 apply --check ../../../docs/upstream-patches/secp256k1-pedersen-validation.patch
```

After applying, rebuild with `make unix` from the repo root: the C usermods
(uhashlib, secp256k1) are compiled into `bin/micropython_unix`, and
`libs/common/bcur.py` is **frozen** via `f469-disco/manifests/unix.py`
(`freeze('../libs/common')`) + root `manifests/unix.py`, so the frozen content
must be regenerated (verified: `frozen_content.c` timestamps + behavior probes
track the edit). Then `make test` (expect 138 OK — see each patch's evidence).

---

## 1. `uhashlib-pbkdf2-validation.patch` — triage G9

**Files touched in the submodule** (all under `f469-disco/usermods/uhashlib/`):

- `hashlib.c` — modified
- `uhmac.c` — modified
- `bufstr.h` — **new file**

**What it fixes.** `hashlib.pbkdf2_hmac(hash_name, password, salt, iterations,
dklen)` in the f469-disco copy did bare `mp_obj_get_int` + `strcmp` with no
validation:

- `dklen=-1` → `vstr_init_len(&vstr, (size_t)-1)` then a ~4 GiB memcpy into a
  tiny allocation → **SEGFAULT, proven** (core dump, exit=139, see evidence).
- `dklen=0` / `iterations=0` → silently produced wrong output instead of
  raising.
- `iterations=-1` → truncated to ~2^32 iterations → **device hang, proven**
  (process had to be killed by timeout).
- The hash-name buffer from `mp_get_buffer_raise` is **not NUL-terminated**;
  `strcmp(typebuf.buf, ...)` reads past the end (masked only by zeroed heap).
  Same pattern in `hashlib.new()` and the `hmac` digestmod check.

The patch adds `PBKDF2_HMAC_MAX_DKLEN` (1 MiB) rejection before allocation,
`iter <= 0` and `l <= 0 || l > PBKDF2_HMAC_MAX_DKLEN` ValueErrors, and a
length-aware `bufstr_eq()` helper (`bufstr.h`) replacing every `strcmp` on
buffer-protocol data in `hashlib_pbkdf2_hmac`, `hashlib_new` and
`hmac_HMAC_make_new_helper`.

**SOURCE origin.** `tab5-esp` repo, `tab5/usermods/uhashlib/{hashlib.c,uhmac.c,bufstr.h}`:

- `2c7aa11b1` (2026-11-20) "fix(high): pbkdf2_hmac argument validation (dklen, iterations)"
- `0c36e8e1c` (2026-11-21) "fix(low): bucket-A robustness fixes + accepted-limitations section" (the `bufstr.h` + `bufstr_eq` conversion)

The same fix is already vendored in **this repo's** `ports/esp32p4/components/uhashlib/`
(verified: `PBKDF2_HMAC_MAX_DKLEN` at `hashlib.c:279`, `iter <= 0` at `:295`,
`bufstr_eq` at `:301`/`:316`, dklen checks at `:308`/`:322` — the triage's
"in-repo" reference). That P4 copy is an adaptation of the SOURCE fix
(`STATIC`→`static`, plus a `MODULE_HASHLIB_ENABLED` fallback define for the
CMake qstr-extraction pass). This patch instead mirrors the fix into
f469-disco's own conventions: `STATIC` macro style and the existing
`#if MODULE_HASHLIB_ENABLED` guard are preserved; `bufstr.h` is picked up via
same-directory quoted include (no `micropython.mk` change needed — build
verified).

**Validation evidence** (acceptance tests: SOURCE `tab5/tests/test_pbkdf2_args.py`, 5 tests, copied verbatim to a scratch dir):

- Pre-patch RED (baseline `bin/micropython_unix`, per-test process isolation):
  - `test_negative_dklen_raises` → **Segmentation fault (core dumped), exit=139**.
    Explicit probe: `micropython_unix -c "import hashlib; hashlib.pbkdf2_hmac('sha256', b'password', b'salt', 100, -1)"` → `Segmentation fault (core dumped)`, `exit=139`.
  - `test_negative_iterations_raises` → **hang**, killed by `timeout 25` (exit=124).
  - `test_zero_dklen_raises`, `test_zero_iterations_raises` → FAIL (`ValueError not raised`).
  - `test_known_vector` → PASS (happy-path baseline; vector
    `07e69971...fe99d8` unchanged by the patch).
- Post-patch GREEN: **5/5**.
- Main suite with the patch applied (`make test`): **Ran 138 tests — OK**.
  (In-tree pbkdf2 callers use valid args: `src/kef.py:81` dklen=32,
  `src/helpers.py:68`.)

---

## 2. `secp256k1-pedersen-validation.patch` — triage G8 (pedersen part)

**File touched in the submodule:** `f469-disco/usermods/secp256k1/mpy/libsecp256k1.c`
(**nested submodule** — apply inside `usermods/secp256k1/`).

**What it fixes.** `secp256k1.pedersen_blind_generator_blind_sum(vals, abfs,
vbfs, n_inputs)` (Liquid blind-sum) accepted arguments without validation:

- Bare `MP_OBJ_TO_PTR(args[i])` on the three list args: a **tuple** has `items`
  at a different offset than a list → wild read; same for `bytes`. → added
  `mp_obj_is_type(args[i], &mp_type_list)` loop raising TypeError "Expected a list".
- Dead `if (n_total < 0)` on a `size_t` (error text "meh") never fires; an
  **empty list** now raises ValueError "Arrays should not be empty".
- **No `n_inputs <= n_total` bound** → `abfs->items[i]` / `vbfs->items[i]`
  read out of bounds → **SEGFAULT, proven** (exit=139). → ValueError "n_inputs
  must not exceed list length".
- Unchecked `mp_get_buffer()` in the fill loop: a non-buffer element (e.g.
  `None`) leaves `buf` uninitialized → wild pointer dereference → **SEGFAULT,
  proven**. → TypeError "Expected a buffer".
- Unchecked `malloc` results → MemoryError "Allocation failed" (with frees).
- Two `return 0;` after `mp_raise_ValueError` (dead code, but wrong type for
  `mp_obj_t`) → `return mp_const_none;`.

**Call-site-safe**: valid inputs behave identically. Proof: the two valid-input
tests (`test_single_output`, `test_one_input_one_output`) pass both pre- and
post-patch, and the only in-tree caller (`src/apps/wallets/liquid/manager.py:416`)
passes `psbtv.num_inputs` against equal-length lists.

**SOURCE origin.** `tab5-esp` repo, `tab5/usermods/secp256k1/mpy/libsecp256k1.c`:

- `53c24dc18` (2026-11-20) "fix(medium): bcur short-payload decode + secp256k1 C binding hardening" (list-type loop + empty-list check)
- `127622bb7` (2026-11-25) "fix(high): pedersen blind sum validates n_inputs against list lengths"
- `a9ad4a010` (2026-11-25) "fix(low): secp binding return values + buffer checks" (return values + `mp_get_buffer` checks)

Deliberately **excluded** (out of G8 scope, not needed by any acceptance test):

- `vstr_clear(&vstr)` on the "Failed to calculate sum" path — comes from a
  different SOURCE commit (`8e6be533f`, 2026-10-24, "secp256k1 error-path
  leaks"); leak hygiene, not validation.
- `PREALLOCATED_CTX_SIZE` validation in `maybe_init_ctx` (`a83a61ccd`) —
  f469-disco's `maybe_init_ctx` has no size check at all, so
  `TestPreallocatedContextSize` passes without it (that test guards the
  constant if the check is ever backported).

**Validation evidence** (acceptance tests: SOURCE `tab5/tests/test_secp_hardening.py`,
16 tests; the 11-test `TestPedersenBlindSumArgs` subset is this patch's criteria):

- Pre-patch RED (per-test process isolation):
  - `test_ninputs_mismatch_raises` (`n_inputs=2` on 1-element lists),
    `test_ninputs_exceeds_len_raises` (`n_inputs=5` on 2-element lists),
    `test_non_buffer_abf_raises_typeerror` → **Segmentation fault (core
    dumped), exit=139** each. Explicit probe:
    `micropython_unix -c "import secp256k1; secp256k1.pedersen_blind_generator_blind_sum([3], [b'1'*32], [b'2'*32], 2)"` → `Segmentation fault (core dumped)`, `exit=139`.
  - `test_tuple_vals_rejected` / `test_tuple_abfs_rejected` /
    `test_tuple_vbfs_rejected` → FAIL `ValueError('Arrays should have the same len')`
    (tuple `->len` wild read happening to mismatch), `test_non_list_rejected`
    and `test_non_buffer_vbf_raises_typeerror` → FAIL (no TypeError raised).
  - `test_empty_lists_rejected`, `test_single_output`,
    `test_one_input_one_output` → PASS pre-patch (the C API already rejected
    the empty case; the valid-input tests are the call-site-safety proof).
- Post-patch GREEN: **11/11** pedersen subset. With the tweak-copy follow-up
  patch also applied: **16/16** for the whole file. With only this patch
  (validated set): 12/16 — the 4 `TestTweakCopySemantics` tests fail by design
  (they assert the unshipped follow-up behavior).
- Main suite with the patch applied (`make test`): **Ran 138 tests — OK**.

---

## 3. `bcur-short-payload.patch` — triage G10

**File touched in the submodule:** `f469-disco/libs/common/bcur.py`.

**What it fixes.** `bcur_decode_stream`'s first-window handling (CBOR length
prefix + payload share the first 8-char window): for **0–3 byte payloads** the
first window extends past the declared length (it also carries padding and
bech32-checksum chars). The old code wrote unclamped `outarr[hdr:]` with
length `lout-hdr` (mixing padding/checksum chars into the output) and hashed
the **whole** 5-byte window (`h.update(outarr)`) while the encoder hashes only
its prefix → checksum verification always failed and the decoded output was
garbage. The fix tracks `hdr` per length-prefix form, raises
`ValueError("Invalid CBOR encoding")` when the first window is shorter than
the header, clamps `ln = min(lout - hdr, cbor_len)`, and hashes only the
actual bytes `h.update(outarr[:hdr + ln])`. Full first windows (payloads ≥ 4
bytes for 1-byte headers, and all larger headers) decode **byte-identically**
before and after.

**SOURCE origin.** `tab5-esp` repo, `tab5/libs/common/bcur.py`, commit
`53c24dc18` (2026-11-20) "fix(medium): bcur short-payload decode + secp256k1
C binding hardening". The patched file is **byte-identical** to SOURCE's
(verified with `diff`). Pure Python — no C involved.

**Validation evidence** (acceptance tests: SOURCE `tab5/tests/test_bcur_short.py`, 8 tests):

- Pre-patch RED: `test_one_byte_payload`, `test_two_byte_payload`,
  `test_three_byte_payload`, `test_empty_payload` → **FAIL** (roundtrip
  mismatch / checksum failure) — exactly the first 4, as triage predicted.
  The 4 boundary tests (`n=4,5,23` / `24,255` / `256,300` / `70000`) PASS
  pre-patch: n=4 is the smallest size that decoded correctly before the fix.
- Post-patch GREEN: **8/8**.
- Main suite with the patch applied (`make test`): **Ran 138 tests — OK**
  (bcur decode paths are exercised: `test_bcur` (TestParseStream),
  `TestBcur2EndToEnd`, the QR-part tests, `src/apps/wallets/manager.py:240`).
- Rebuild note: `bcur.py` is frozen via the manifest → `make unix` required
  after applying (frozen-content regeneration verified).

---

## Follow-up (NOT shipped as a patch): secp256k1 tweak copy semantics — triage G8 (part 2)

**What changes upstream.** `ec_privkey_tweak_add`, `ec_privkey_tweak_mul`,
`ec_pubkey_tweak_add`, `ec_pubkey_tweak_mul` currently write through
`MP_BUFFER_READ` into the **caller's** bytes object and return `None`. SOURCE
returns a **fresh bytes object** and leaves the input untouched (writing
through a READ buffer mutates the caller's data — surprising and unsafe for
an API that advertises read-only access).

**Why it cannot ship standalone in this repo.** Four main-repo call sites rely
on the in-place semantics and **discard the return value** (line refs verified
on this branch):

| Call site | Context |
|---|---|
| `src/apps/wallets/liquid/manager.py:466` | range-proof generation: `ec_pubkey_tweak_mul(pub, rangeproof_nonce)` then `ec_pubkey_serialize(pub)` |
| `src/apps/wallets/liquid/wallet.py:71` | rangeproof rewind: `ec_pubkey_tweak_mul(pub, blinding_key)` then `ec_pubkey_serialize(pub)` |
| `src/keystore/javacard/applets/securechannel.py:126` | secure channel EE mode: `ec_pubkey_tweak_mul(pub, secret)` then serialize |
| `src/keystore/javacard/applets/securechannel.py:153` | secure channel SE mode: same pattern |

Required updates when the change lands upstream — rebind the return value:

```python
pub = secp256k1.ec_pubkey_tweak_mul(pub, ...)
```

SOURCE demonstrates exactly this for the two securechannel sites in the same
commit (`53c24dc18` → `tab5/src/keystore/javacard/applets/securechannel.py`:
`secp256k1.ec_pubkey_tweak_mul(pub, secret)` → `pub =
secp256k1.ec_pubkey_tweak_mul(pub, secret)`). The Liquid sites do not exist in
SOURCE's `tab5` tree (Liquid was removed there by `d16d376be` "fix(criticals):
remove Liquid (Elements) from the build"); the same mechanical rebind applies
(they are identical to the vendored `specter-diy` reference copies at the same
line numbers).

**Validation evidence and decision.**

- Scratch tests **with** the tweak patch applied: `TestTweakCopySemantics`
  **4/4 GREEN** (pre-patch they are 4/4 FAIL: `TypeError: object of type
  'NoneType' has no len()` — the APIs return `None`).
- Main suite **with** the tweak patch applied (all four patches in the tree):
  **FAIL** — `test_pset (SignTest)` prints `Failed to rewind the proof` and
  raises `AssertionError` at `test/tests/test_sign.py:118`: the `wallet.py:71`
  site gets an untweaked `pub` (return value discarded) → wrong rewind nonce →
  `RewindError` → `preprocess_psbt` cannot match the wallet. (`manager.py:466`
  would break range-proof generation the same way if the run got that far.)
  Per the validation protocol the tweak-copy change was therefore **reverted
  from the validated set and demoted to this documented follow-up**; the three
  patches above were re-verified green without it (138 OK).
- The diff below was validated during that experiment: it applies cleanly to
  the pristine nested tree (`git apply --check` OK against `4babb3f`) and
  applied + reverse-applied cleanly on top of the pedersen patch. Rebase it if
  the nested gitlink moves upstream.
- Note: `test/tests_native/test_nfc_smartcard.py` installs an `_InPlace` shim
  documented as "secp256k1 as the firmware has it: tweak_mul changes the key
  given" — when this change lands, that shim can be retired (the base binding
  will match the firmware). It is outside the unix `make test` suite.

**Exact diff** (base: `f469-disco/usermods/secp256k1` @ `4babb3f`; SOURCE
origin `53c24dc18`, the four `usecp256k1_ec_*_tweak_*` functions in
`tab5/usermods/secp256k1/mpy/libsecp256k1.c`):

```diff
diff --git a/mpy/libsecp256k1.c b/mpy/libsecp256k1.c
index 7df2891..606dfbc 100644
--- a/mpy/libsecp256k1.c
+++ b/mpy/libsecp256k1.c
@@ -528,7 +528,9 @@ static mp_obj_t usecp256k1_ec_pubkey_negate(mp_obj_t arg){
 
 static MP_DEFINE_CONST_FUN_OBJ_1(usecp256k1_ec_pubkey_negate_obj, usecp256k1_ec_pubkey_negate);
 
-// tweak private key in place
+// add tweak to private key, returns the tweaked key (copy semantics: the
+// input buffer is not modified — writing through MP_BUFFER_READ would mutate
+// the caller's bytes object)
 static mp_obj_t usecp256k1_ec_privkey_tweak_add(mp_obj_t privarg, const mp_obj_t tweakarg){
     maybe_init_ctx();
     mp_buffer_info_t privbuf;
@@ -545,12 +547,17 @@ static mp_obj_t usecp256k1_ec_privkey_tweak_add(mp_obj_t privarg, const mp_obj_t
         return mp_const_none;
     }
 
-    int res = secp256k1_ec_privkey_tweak_add(ctx, privbuf.buf, tweakbuf.buf);
+    vstr_t priv2;
+    vstr_init_len(&priv2, 32);
+    memcpy((byte*)priv2.buf, privbuf.buf, 32);
+
+    int res = secp256k1_ec_privkey_tweak_add(ctx, priv2.buf, tweakbuf.buf);
     if(!res){ // never happens according to the API
+        vstr_clear(&priv2);
         mp_raise_ValueError(MP_ERROR_TEXT("Failed to tweak the private key"));
         return mp_const_none;
     }
-    return mp_const_none;
+    return mp_obj_new_bytes_from_vstr(&priv2);
 }
 
 static MP_DEFINE_CONST_FUN_OBJ_2(usecp256k1_ec_privkey_tweak_add_obj, usecp256k1_ec_privkey_tweak_add);
@@ -586,7 +593,7 @@ static mp_obj_t usecp256k1_ec_privkey_add(mp_obj_t privarg, const mp_obj_t tweak
 
 static MP_DEFINE_CONST_FUN_OBJ_2(usecp256k1_ec_privkey_add_obj, usecp256k1_ec_privkey_add);
 
-// tweak public key in place (add tweak * Generator)
+// add tweak * Generator to public key, returns the tweaked key (copy semantics)
 static mp_obj_t usecp256k1_ec_pubkey_tweak_add(mp_obj_t pubarg, const mp_obj_t tweakarg){
     maybe_init_ctx();
     mp_buffer_info_t pubbuf;
@@ -610,8 +617,11 @@ static mp_obj_t usecp256k1_ec_pubkey_tweak_add(mp_obj_t pubarg, const mp_obj_t t
         mp_raise_ValueError(MP_ERROR_TEXT("Failed to tweak the public key"));
         return mp_const_none;
     }
-    memcpy(pubbuf.buf, pub.data, 64);
-    return mp_const_none;
+
+    vstr_t pubbuf2;
+    vstr_init_len(&pubbuf2, 64);
+    memcpy((byte*)pubbuf2.buf, pub.data, 64);
+    return mp_obj_new_bytes_from_vstr(&pubbuf2);
 }
 
 static MP_DEFINE_CONST_FUN_OBJ_2(usecp256k1_ec_pubkey_tweak_add_obj, usecp256k1_ec_pubkey_tweak_add);
@@ -649,7 +659,7 @@ static mp_obj_t usecp256k1_ec_pubkey_add(mp_obj_t pubarg, const mp_obj_t tweakar
 
 static MP_DEFINE_CONST_FUN_OBJ_2(usecp256k1_ec_pubkey_add_obj, usecp256k1_ec_pubkey_add);
 
-// tweak private key in place (multiply by tweak)
+// multiply private key by tweak, returns the tweaked key (copy semantics)
 static mp_obj_t usecp256k1_ec_privkey_tweak_mul(mp_obj_t privarg, const mp_obj_t tweakarg){
     maybe_init_ctx();
     mp_buffer_info_t privbuf;
@@ -666,17 +676,22 @@ static mp_obj_t usecp256k1_ec_privkey_tweak_mul(mp_obj_t privarg, const mp_obj_t
         return mp_const_none;
     }
 
-    int res = secp256k1_ec_privkey_tweak_mul(ctx, privbuf.buf, tweakbuf.buf);
+    vstr_t priv2;
+    vstr_init_len(&priv2, 32);
+    memcpy((byte*)priv2.buf, privbuf.buf, 32);
+
+    int res = secp256k1_ec_privkey_tweak_mul(ctx, priv2.buf, tweakbuf.buf);
     if(!res){ // never happens according to the API
-        mp_raise_ValueError(MP_ERROR_TEXT("Failed to tweak the public key"));
+        vstr_clear(&priv2);
+        mp_raise_ValueError(MP_ERROR_TEXT("Failed to tweak the private key"));
         return mp_const_none;
     }
-    return mp_const_none;
+    return mp_obj_new_bytes_from_vstr(&priv2);
 }
 
 static MP_DEFINE_CONST_FUN_OBJ_2(usecp256k1_ec_privkey_tweak_mul_obj, usecp256k1_ec_privkey_tweak_mul);
 
-// tweak public key in place (multiply by tweak)
+// multiply public key by tweak, returns the tweaked key (copy semantics)
 static mp_obj_t usecp256k1_ec_pubkey_tweak_mul(mp_obj_t pubarg, const mp_obj_t tweakarg){
     maybe_init_ctx();
     mp_buffer_info_t pubbuf;
@@ -700,8 +715,11 @@ static mp_obj_t usecp256k1_ec_pubkey_tweak_mul(mp_obj_t pubarg, const mp_obj_t t
         mp_raise_ValueError(MP_ERROR_TEXT("Failed to tweak the public key"));
         return mp_const_none;
     }
-    memcpy(pubbuf.buf, pub.data, 64);
-    return mp_const_none;
+
+    vstr_t pubbuf2;
+    vstr_init_len(&pubbuf2, 64);
+    memcpy((byte*)pubbuf2.buf, pub.data, 64);
+    return mp_obj_new_bytes_from_vstr(&pubbuf2);
 }
 
 static MP_DEFINE_CONST_FUN_OBJ_2(usecp256k1_ec_pubkey_tweak_mul_obj, usecp256k1_ec_pubkey_tweak_mul);
```

---

## Validation harness

- The three acceptance-test files were copied **verbatim** from SOURCE
  (`tab5/tests/test_pbkdf2_args.py` — 5 tests, added by `2c7aa11b1`;
  `tab5/tests/test_secp_hardening.py` — 16 tests, added by `53c24dc18`,
  extended by `127622bb7`/`a83a61ccd`/`a9ad4a010`;
  `tab5/tests/test_bcur_short.py` — 8 tests, added by `53c24dc18`) into a
  scratch dir outside the repo (`/tmp/opencode/patches/`, never into
  `test/tests/`).
- The scratch runner mirrors `test/run_tests.py`'s `sys.path` setup (absolute
  paths: `src`, `f469-disco/libs/common`, embit src, `libs/unix`,
  `usermods/udisplay_f469/display_unixport`, `f469-disco/tests` for the
  `unittest` shim) plus the scratch dir. No display init — these tests need
  only the `hashlib`/`secp256k1` C usermods, the frozen `bcur`, and the
  unittest shim.
- Pre-patch runs used **per-test process isolation** (subshell + `timeout 25`)
  because of the proven segfaults and the iterations hang; the shim
  (`f469-disco/tests/unittest.py`) re-raises on first failure, so whole-file
  runs cannot produce per-test RED evidence on a crashing target.
- Counts: pre-patch **20 RED / 9 PASS** of 29 (the 9 pre-patch passes:
  known-vector, 3 call-site-safe pedersen tests, ctx-size test, 4 bcur
  boundary tests). Post-patch with all four changes: **29/29**. Post-patch
  with the validated three: **25/29** (the 4 tweak-copy tests fail by design).
- Main suite (`make test`, 138 tests): validated three applied → **OK**;
  all four applied → **test_pset FAIL** (see follow-up section); final
  reverted state → **OK**.

## State guarantee (end of validation)

- `git -C f469-disco status` → clean; nested `usermods/secp256k1` status → clean.
- Main repo `git status` → only this `docs/upstream-patches/` directory added;
  the `f469-disco` submodule pointer is **unchanged** (`dfe122d`, never
  `git add`ed).
- `make test` on the reverted submodule → **Ran 138 tests — OK**.
- The reverted binary segfaults again on the `dklen=-1` probe (exit=139),
  confirming the committed state is the vulnerable upstream state and that the
  patches (not a stale binary) produced the green runs.

## Patch files

| File | Submodule target | `git apply --check` (pristine, 2026-12-09) |
|---|---|---|
| `uhashlib-pbkdf2-validation.patch` (136 lines) | `f469-disco` (`usermods/uhashlib/`) | OK |
| `secp256k1-pedersen-validation.patch` (82 lines) | `f469-disco/usermods/secp256k1` (`mpy/libsecp256k1.c`) | OK |
| `bcur-short-payload.patch` (51 lines) | `f469-disco` (`libs/common/bcur.py`) | OK |
| tweak-copy diff (follow-up, inline above) | `f469-disco/usermods/secp256k1` | OK (not shipped as a file — see follow-up section) |