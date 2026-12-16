#include <stdint.h>
#include <string.h>
#include <stdio.h>

// 0x40000 = ukuran bawaan di amOsinfoGetBaseBoardSramSize (terbukti dari kode game)
#define SRAM_SIZE 0x40000
static uint8_t g_sram[SRAM_SIZE];

void sram_load(const char *path) {
    FILE *f = fopen(path, "rb");
    if (f) { fread(g_sram, 1, SRAM_SIZE, f); fclose(f); }
}
void sram_save(const char *path) {
    FILE *f = fopen(path, "wb");
    if (f) { fwrite(g_sram, 1, SRAM_SIZE, f); fclose(f); }
}

uint32_t my_bcSramGetSize(void) { return SRAM_SIZE; }

// TERBUKTI (bcCmdTestSdramResult, amBackupWrapper_BbBuSramRead):
// bcSramCopyFrom(buf RAM, offset SRAM, panjang)
uint32_t my_bcSramCopyFrom(uint32_t buf, uint32_t sram_off, uint32_t len) {
    if ((buf | sram_off | len) & 3) return 0xffffffff;
    if (sram_off + len > SRAM_SIZE) return 0xffffffff;   // batas: dugaan
    memcpy((void*)buf, g_sram + sram_off, len);
    return len;
}

// TERBUKTI (bcCmdTestSdramSetup):
// bcSramCopyTo(offset SRAM, buf RAM, panjang)
uint32_t my_bcSramCopyTo(uint32_t sram_off, uint32_t buf, uint32_t len) {
    if ((sram_off | buf | len) & 3) return 0xffffffff;
    if (sram_off + len > SRAM_SIZE) return 0xffffffff;   // batas: dugaan
    memcpy(g_sram + sram_off, (void*)buf, len);
    return len;
}
