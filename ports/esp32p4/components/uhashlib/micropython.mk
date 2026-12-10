# Build deste usermod para o ports/unix (harness de teste no host, ver
# test_uhashlib.py). O caminho IDF/CMake usa o micropython.cmake do mesmo
# diretorio e ignora este arquivo.
BITCOIN_MOD_DIR := $(USERMOD_DIR)

SRC_USERMOD += $(BITCOIN_MOD_DIR)/crypto/ripemd160.c
SRC_USERMOD += $(BITCOIN_MOD_DIR)/crypto/sha2.c
SRC_USERMOD += $(BITCOIN_MOD_DIR)/crypto/hmac.c
SRC_USERMOD += $(BITCOIN_MOD_DIR)/crypto/pbkdf2.c
SRC_USERMOD += $(BITCOIN_MOD_DIR)/crypto/memzero.c
SRC_USERMOD += $(BITCOIN_MOD_DIR)/hashlib.c
SRC_USERMOD += $(BITCOIN_MOD_DIR)/uhmac.c

# O sha2.c vendorizado aciona o -Werror do ports/unix em array-parameter
# (GCC de host 16); suprimir apenas essa classe. Um -Wno-error generalizado
# nao funciona: o port acrescenta o proprio -Werror depois do
# CFLAGS_USERMOD.
CFLAGS_USERMOD += -I$(BITCOIN_MOD_DIR)/crypto -Wno-array-parameter