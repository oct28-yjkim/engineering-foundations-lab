#define _GNU_SOURCE
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

enum { MIN_MIB = 8, MAX_MIB = 256, PASSES = 4 };

static void report_placement(const char *phase, const void *address)
{
    FILE *maps = fopen("/proc/self/numa_maps", "r");
    if (maps == NULL) {
        printf("placement-%s=unavailable\n", phase);
        return;
    }

    char line[1024];
    while (fgets(line, sizeof line, maps) != NULL) {
        char *policy;
        uintptr_t start = strtoumax(line, &policy, 16);
        if (start == (uintptr_t)address) {
            printf("placement-%s=%s", phase, policy + 1);
            fclose(maps);
            return;
        }
    }
    fclose(maps);
    printf("placement-%s=unavailable\n", phase);
}

static int run_experiment(void *address, size_t bytes, size_t page_size)
{
    volatile uint64_t *words = address;
    size_t word_count = bytes / sizeof *words;
    size_t words_per_page = page_size / sizeof *words;

    report_placement("before", address);
    for (size_t i = 0; i < word_count; i += words_per_page)
        words[i] = 1;
    report_placement("after", address);

    struct timespec start, end;
    if (clock_gettime(CLOCK_MONOTONIC, &start) == -1) {
        perror("clock_gettime");
        return EXIT_FAILURE;
    }
    uint64_t checksum = 0;
    for (int pass = 0; pass < PASSES; pass++)
        for (size_t i = 0; i < word_count; i++)
            checksum += words[i];
    if (clock_gettime(CLOCK_MONOTONIC, &end) == -1) {
        perror("clock_gettime");
        return EXIT_FAILURE;
    }

    double seconds = (double)(end.tv_sec - start.tv_sec)
        + (double)(end.tv_nsec - start.tv_nsec) / 1000000000.0;
    if (seconds <= 0 || checksum != (bytes / page_size) * PASSES) {
        fputs("invalid duration or checksum\n", stderr);
        return EXIT_FAILURE;
    }
    printf("size_mib=%zu passes=%d page_size=%zu\n", bytes / 1048576, PASSES, page_size);
    printf("read_mib_per_s=%.2f\n", (double)bytes * PASSES / 1048576.0 / seconds);
    puts("checksum=verified");
    return EXIT_SUCCESS;
}

int main(int argc, char **argv)
{
    unsigned long mib = 64;
    if (argc == 2) {
        char *end;
        errno = 0;
        mib = strtoul(argv[1], &end, 10);
        if (errno != 0 || end == argv[1] || *end != '\0')
            mib = 0;
    }
    if (argc > 2 || mib < MIN_MIB || mib > MAX_MIB) {
        fprintf(stderr, "usage: %s [%d..%d MiB]\n", argv[0], MIN_MIB, MAX_MIB);
        return EXIT_FAILURE;
    }

    long system_page_size = sysconf(_SC_PAGESIZE);
    if (system_page_size <= 0) {
        fputs("page size unavailable\n", stderr);
        return EXIT_FAILURE;
    }
    size_t page_size = (size_t)system_page_size;
    size_t bytes = (size_t)mib * 1048576;
    if (bytes % page_size != 0 || page_size % sizeof(uint64_t) != 0) {
        fputs("unsupported page size\n", stderr);
        return EXIT_FAILURE;
    }

    /* Guard pages keep the measured region distinct in /proc/self/numa_maps. */
    size_t mapping_size = bytes + 2 * page_size;
    char *region = mmap(NULL, mapping_size, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (region == MAP_FAILED) {
        perror("mmap");
        return EXIT_FAILURE;
    }
    if (mprotect(region + page_size, bytes, PROT_READ | PROT_WRITE) == -1) {
        perror("mprotect");
        munmap(region, mapping_size);
        return EXIT_FAILURE;
    }
    int result = run_experiment(region + page_size, bytes, page_size);
    munmap(region, mapping_size);
    return result;
}
