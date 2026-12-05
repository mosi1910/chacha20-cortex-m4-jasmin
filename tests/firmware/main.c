#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "chacha20_wrapper.h"
#include "hal.h"

#define MAX_OUTPUT 1025u
#define GUARD_BYTES 32u
#define ARENA_SIZE (GUARD_BYTES + 3u + MAX_OUTPUT + GUARD_BYTES)

static uint8_t arena[ARENA_SIZE] __attribute__((aligned(4)));
static char command[256];
static char response[2u * MAX_OUTPUT + 128u];

static int nibble(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

static int decode(const char *text, uint8_t *out, size_t count) {
    if (strlen(text) != count * 2u) return 0;
    for (size_t i = 0; i < count; i++) {
        int hi = nibble(text[i * 2u]);
        int lo = nibble(text[i * 2u + 1u]);
        if (hi < 0 || lo < 0) return 0;
        out[i] = (uint8_t)((hi << 4) | lo);
    }
    return 1;
}

static uint8_t sentinel(uint32_t index, uint32_t salt) {
    return (uint8_t)(0xa5u ^ (index * 37u + salt));
}

/* XTEST <S|E> <length> <offset> <counter> <salt> <key-hex> <nonce-hex> */
static void handle_command(const char *text) {
    char mode, extra;
    char key_hex[65], nonce_hex[25];
    uint32_t length, offset, counter, salt;
    uint8_t key[32], nonce[12], original_key[32], original_nonce[12];
    uint32_t state[16] __attribute__((aligned(4)));
    uint32_t original_state[16];
    int count = sscanf(text, "XTEST %c %" SCNu32 " %" SCNu32 " %" SCNu32
                       " %" SCNu32 " %64s %24s %c", &mode, &length, &offset,
                       &counter, &salt, key_hex, nonce_hex, &extra);
    if (count != 7 || (mode != 'S' && mode != 'E') || length > MAX_OUTPUT ||
        offset > 3u || salt > 255u || (mode == 'S' && counter != 0u)) {
        hal_send_str("ERR Invalid extended-test arguments");
        return;
    }
    /* A request may consume the last valid counter, but may not wrap and
       generate additional blocks under the same nonce. */
    uint64_t blocks = ((uint64_t)length + 63u) / 64u;
    if (blocks > UINT64_C(0x100000000) - counter ||
        !decode(key_hex, key, sizeof(key)) ||
        !decode(nonce_hex, nonce, sizeof(nonce))) {
        hal_send_str("ERR Invalid counter range or hex input");
        return;
    }

    memcpy(original_key, key, sizeof(key));
    memcpy(original_nonce, nonce, sizeof(nonce));
    for (uint32_t i = 0; i < ARENA_SIZE; i++) arena[i] = sentinel(i, salt);
    uint32_t start = GUARD_BYTES + offset;
    uint8_t *out = arena + start;
    uint32_t next_counter = 0;
    int state_ok = 1;

    if (mode == 'S') {
        crypto_stream_chacha20_ietf(out, nonce, key, length);
    } else {
        test_chacha20_keysetup(state, key);
        test_chacha20_ietf_ivsetup(state, nonce);
        state[12] = counter;
        memcpy(original_state, state, sizeof(state));
        /* msg_ptr is intentionally unused by this assignment's API. */
        test_chacha20_encrypt_bytes(state, NULL, out, length);
        next_counter = state[12];
        for (uint32_t i = 0; i < 16u; i++) {
            if (i != 12u && state[i] != original_state[i]) state_ok = 0;
        }
    }

    int guards_ok = 1;
    for (uint32_t i = 0; i < ARENA_SIZE; i++) {
        if ((i < start || i >= start + length) && arena[i] != sentinel(i, salt))
            guards_ok = 0;
    }
    int inputs_ok = memcmp(key, original_key, sizeof(key)) == 0 &&
                    memcmp(nonce, original_nonce, sizeof(nonce)) == 0;
    int pos = snprintf(response, sizeof(response), "OK %d %d %d %" PRIu32
                       " %" PRIu32 " ", guards_ok, inputs_ok, state_ok,
                       next_counter, (uint32_t)((uintptr_t)out & 3u));
    if (length == 0u) {
        response[pos++] = '-';
    } else {
        static const char digits[] = "0123456789abcdef";
        for (uint32_t i = 0; i < length; i++) {
            response[pos++] = digits[out[i] >> 4];
            response[pos++] = digits[out[i] & 15u];
        }
    }
    response[pos] = '\0';
    hal_send_str(response);
}

int main(void) {
    hal_setup(CLOCK_BENCHMARK);
    hal_send_str("Extended ChaCha20 correctness harness ready");
    for (;;) {
        if (hal_recv_str(command, sizeof(command)) != 0u) handle_command(command);
    }
}
