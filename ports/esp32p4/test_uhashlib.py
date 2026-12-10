"""Testes do modulo hashlib/hmac do usermod C uhashlib.

    ports/esp32p4/tools/push.py ports/esp32p4/test_uhashlib.py:/test_uhashlib.py \
        "import test_uhashlib"

Dois grupos de casos:

* vetores publicos (RFC 4231 e a semente BIP39 do mnemonico de teste, os
  mesmos de test_platform.py): o caminho feliz deve permanecer
  byte-identivel entre mudancas no C;
* validacao de argumentos de pbkdf2_hmac/hashlib.new: reproduz os achados
  da auditoria de 2026-11 -- dklen negativo escrevia fora do buffer
  (segfault na placa), iterations negativo travava o dispositivo (~4
  bilioes de iteracoes), e strcmp sobre buffers nao terminados aceitava
  nomes de hash com NUL embutido.

O caso iterations=-1 so termina de verdade com a validacao implementada;
no codigo ainda nao enduresco ele trava, entao roda por ultimo (no harness
de host, rode o script sob `timeout`).

Para rodar no host sem placa, o proprio usermod tem um micropython.mk para
o ports/unix (o caminho IDF/CMake usa o micropython.cmake do mesmo
diretorio e ignora o .mk). O USER_C_MODULES precisa apontar para um pai
de diretorio com micropython.mk (py.mk globa */micropython.mk), por isso o
symlink; o variant "minimal" desliga slice/binascii por padrao, entao use
"standard" desligando o que exige submodules ausentes:

    mkdir -p /tmp/ucm && ln -sf "$(pwd)/ports/esp32p4/components/uhashlib" /tmp/ucm/uhashlib
    make -C ports/esp32p4/deps/micropython/ports/unix VARIANT=standard \
        MICROPY_PY_SSL=0 MICROPY_PY_BTREE=0 MICROPY_PY_FFI=0 \
        MICROPY_VFS_FAT=0 MICROPY_VFS_LFS1=0 MICROPY_VFS_LFS2=0 \
        USER_C_MODULES=/tmp/ucm CFLAGS_EXTRA="-DMICROPY_PY_HASHLIB=0" -j"$(nproc)"
    ports/esp32p4/deps/micropython/ports/unix/build-standard/micropython \
        ports/esp32p4/test_uhashlib.py

O script termina com exit code 1 se qualquer caso falhar (gate de harness).
"""

import binascii
import hashlib
import hmac
import sys

FAILURES = []


def check(name, ok, detail=""):
    print("%-7s %-24s %s" % ("OK" if ok else "FALHOU", name, detail))
    if not ok:
        FAILURES.append(name)


# Os mesmos vetores de test_platform.py, mais sha1 e o modulo hmac.
VECTORS = (
    ("sha256 abc", lambda: hashlib.sha256(b"abc").digest(),
     "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
    ("sha512 abc", lambda: hashlib.sha512(b"abc").digest()[:32],
     "ddaf35a193617abacc417349ae20413112e6fa4e89a97ea20a9eeee64b55d39a"),
    ("sha1 abc", lambda: hashlib.sha1(b"abc").digest(),
     "a9993e364706816aba3e25717850c26c9cd0d89d"),
    ("ripemd160 abc", lambda: hashlib.ripemd160(b"abc").digest(),
     "8eb208f7e05d987a9b044a8e98c6b087f15a0bfc"),
    # RFC 4231, caso de teste 1 (SHA-512)
    ("hmac_sha512", lambda: hashlib.hmac_sha512(b"\x0b" * 20, b"Hi There")[:32],
     "87aa7cdea5ef619d4ff0b4241a1d6cb02379f4e2ce4ec2787ad0b30545e17cde"),
    # O modulo hmac (uhmac.c) deve casar com hashlib.hmac_sha512
    ("hmac module", lambda: hmac.new(b"\x0b" * 20, b"Hi There", "sha512").digest()[:32],
     "87aa7cdea5ef619d4ff0b4241a1d6cb02379f4e2ce4ec2787ad0b30545e17cde"),
    # BIP39 com passphrase VAZIA. O vetor oficial usa "TREZOR" e da um valor
    # diferente; confundir os dois gera um falso negativo convincente.
    ("bip39 seed", lambda: hashlib.pbkdf2_hmac(
        "sha512",
        b"abandon " * 11 + b"about",
        b"mnemonic", 2048, 64)[:32],
     "5eb00bbddcf069084889a8ab9155568165f5c453ccb85e70811aaed6f6da5fc1"),
)


def test_vectors():
    for name, run, expected in VECTORS:
        got = binascii.hexlify(run()).decode()
        check(name, got == expected, "" if got == expected else got)


def expect_valueerror(name, run):
    """run() deve levantar ValueError; qualquer outra saida e falha."""
    try:
        result = run()
    except ValueError:
        check(name, True, "ValueError")
        return
    except Exception as exc:
        # No codigo nao enduresco, dklen=-1 levanta MemoryError no host
        # (alocacao de ~4 GiB) e trava/segfaulta na placa.
        check(name, False, "%s: %s" % (type(exc).__name__, exc))
        return
    detail = ("retornou %d bytes" % len(result)
              if hasattr(result, "__len__") else "retornou %r" % (result,))
    check(name, False, detail)


def test_validation():
    password = b"password"
    salt = b"salt"
    # Casos seguros primeiro; o que trava o codigo nao enduresco vai por ultimo.
    expect_valueerror("new com NUL", lambda: hashlib.new(b"sha256\x00"))
    expect_valueerror("pbkdf2 NUL", lambda: hashlib.pbkdf2_hmac(b"sha256\x00", password, salt, 100, 32))
    expect_valueerror("dklen=0", lambda: hashlib.pbkdf2_hmac("sha256", password, salt, 100, 0))
    expect_valueerror("dklen>1MiB", lambda: hashlib.pbkdf2_hmac("sha256", password, salt, 100, 2 * 1024 * 1024))
    expect_valueerror("dklen=-1", lambda: hashlib.pbkdf2_hmac("sha256", password, salt, 100, -1))
    expect_valueerror("iterations=0", lambda: hashlib.pbkdf2_hmac("sha256", password, salt, 0, 32))
    # Por ultimo: sem a validacao, iterations=-1 roda ~4 bilioes de
    # iteracoes (trava a placa; no host, o `timeout` mata o processo).
    expect_valueerror("iterations=-1", lambda: hashlib.pbkdf2_hmac("sha256", password, salt, -1, 32))


def main():
    test_vectors()
    test_validation()
    if FAILURES:
        print("FALHARAM: %s" % ", ".join(FAILURES))
        sys.exit(1)
    print("todos os casos OK")


main()