/* CRC-32C (Castagnoli) with one input buffer and two implementations.
 * Build for the baseline ISA. Only crc_instruction may use SSE4.2.
 */
#define _POSIX_C_SOURCE 200809L
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#if defined(__x86_64__) && (defined(__GNUC__) || defined(__clang__))
#include <nmmintrin.h>
#define X86_CRC 1
#endif

typedef uint32_t (*crc_fn)(const unsigned char *p, size_t n);
static uint32_t table[256];

static uint32_t crc_table(const unsigned char *p, size_t n) {
    uint32_t c = UINT32_MAX;
    for (size_t i = 0; i < n; i++)
        c = table[(c ^ p[i]) & 255] ^ (c >> 8);
    return ~c;
}

#ifdef X86_CRC
__attribute__((target("sse4.2"), noinline))
static uint32_t crc_instruction(const unsigned char *p, size_t n) {
    uint64_t c = UINT32_MAX;
    while (n >= 8) {
        uint64_t word;
        memcpy(&word, p, sizeof(word));
        c = _mm_crc32_u64(c, word);
        p += 8;
        n -= 8;
    }
    while (n--)
        c = _mm_crc32_u8((uint32_t)c, *p++);
    return ~(uint32_t)c;
}
#endif

static int correct(crc_fn f) {
    const unsigned char zero[32] = {0};
    return f(zero, 0) == 0 && f(zero, 32) == 0x8a9136aaU &&
           f((const unsigned char *)"123456789", 9) == 0xe3069283U;
}

static int64_t ns(clockid_t id) {
    struct timespec t;
    if (clock_gettime(id, &t) != 0) {
        perror("clock_gettime");
        exit(1);
    }
    return t.tv_sec * INT64_C(1000000000) + t.tv_nsec;
}

int main(int argc, char **argv) {
    int portable = argc == 2 && strcmp(argv[1], "--software-only") == 0;
    if (argc > 1 && !portable) {
        fputs("usage: crc32c [--software-only]\n", stderr);
        return 2;
    }
    for (uint32_t i = 0; i < 256; i++) {
        uint32_t c = i;
        for (int b = 0; b < 8; b++)
            c = (c >> 1) ^ ((c & 1) ? 0x82f63b78U : 0);
        table[i] = c;
    }
    /* Volatile function pointers keep the timed calls observable. */
    crc_fn volatile impl[2] = {crc_table, NULL};
#ifdef X86_CRC
    if (!portable && __builtin_cpu_supports("sse4.2"))
        impl[1] = crc_instruction;
#endif
    if (!correct(impl[0]) || (impl[1] && !correct(impl[1]))) {
        fputs("CRC32C known-answer test failed\n", stderr);
        return 1;
    }
    if (!impl[1]) {
        puts(portable ? "SKIP software-only" : "SKIP x86-64-SSE4.2-unavailable");
        return 0;
    }
    const size_t n = 16 * 1024 * 1024;
    unsigned char *data = malloc(n);
    if (!data) return 1;
    uint32_t seed = 42;
    for (size_t i = 0; i < n; i++) {
        seed = seed * 1664525U + 1013904223U;
        data[i] = (unsigned char)(seed >> 24);
    }
    /* One untimed pass for each implementation, including first touch. */
    uint32_t answer = impl[0](data, n);
    if (impl[1](data, n) != answer) {
        free(data);
        return 1;
    }
    puts("pair,order,path,bytes,crc32c,wall_ns,cpu_ns");
    for (int pair = 0; pair < 6; pair++) {
        for (int order = 0; order < 2; order++) {
            int which = (pair & 1) ^ order;
            int64_t start = ns(CLOCK_MONOTONIC);
            int64_t cpu = ns(CLOCK_PROCESS_CPUTIME_ID);
            uint32_t result = impl[which](data, n);
            cpu = ns(CLOCK_PROCESS_CPUTIME_ID) - cpu;
            int64_t wall = ns(CLOCK_MONOTONIC) - start;
            if (result != answer || cpu <= 0 || wall <= 0) {
                free(data);
                return 1;
            }
            printf("%d,%d,%s,%zu,%08" PRIx32 ",%" PRId64 ",%" PRId64 "\n",
                   pair + 1, order + 1, which ? "sse42" : "table", n, result, wall, cpu);
        }
    }
    free(data);
    return 0;
}
