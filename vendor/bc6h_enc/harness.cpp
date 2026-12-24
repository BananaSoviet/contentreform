// Prueba aislada de bc6h_enc (MIT). Solo lee/escribe ficheros bajo build/.
// Uso: harness enc <float_rgba_in> <bc6h_out> ; harness dec <bc6h_in> <float_rgba_out>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <chrono>
#include <vector>
#include <string>

#define BC6H_ENC_IMPLEMENTATION
#include "bc6h_enc.h"

static bool read_all(const char* path, std::vector<unsigned char>& out) {
    FILE* f = std::fopen(path, "rb");
    if (!f) return false;
    unsigned char buf[65536];
    size_t n;
    while ((n = std::fread(buf, 1, sizeof(buf), f)) > 0) out.insert(out.end(), buf, buf + n);
    std::fclose(f);
    return true;
}

static bool write_all(const char* path, const std::vector<unsigned char>& data) {
    FILE* f = std::fopen(path, "wb");
    if (!f) return false;
    if (!data.empty()) std::fwrite(data.data(), 1, data.size(), f);
    std::fclose(f);
    return true;
}

int main(int argc, char** argv) {
    if (argc != 4) { std::printf("usage: harness enc|dec in out\n"); return 2; }
    const std::string mode = argv[1];
    std::vector<unsigned char> raw;
    if (!read_all(argv[2], raw)) { std::printf("ERR read %s\n", argv[2]); return 3; }
    const size_t frame = mode == "enc" ? 256 : 16; // 16 pixeles x 4 float32 | 1 bloque BC6H
    if (raw.size() % frame != 0) { std::printf("ERR size %zu not multiple of %zu\n", raw.size(), frame); return 4; }
    const size_t blocks = raw.size() / frame;
    std::vector<unsigned char> out;
    out.reserve(blocks * (mode == "enc" ? 16 : 256));
    auto t0 = std::chrono::steady_clock::now();
    for (size_t b = 0; b < blocks; ++b) {
        const unsigned char* p = raw.data() + b * frame;
        if (mode == "enc") {
            float pix[16 * 4];
            std::memcpy(pix, p, sizeof(pix));
            unsigned char block[16];
            bc6h_enc::EncodeBC6HU(block, pix);
            out.insert(out.end(), block, block + 16);
        } else {
            float pix[16 * 4];
            bc6h_enc::DecodeBC6HU(pix, p);
            const unsigned char* q = reinterpret_cast<const unsigned char*>(pix);
            out.insert(out.end(), q, q + sizeof(pix));
        }
    }
    auto t1 = std::chrono::steady_clock::now();
    if (!write_all(argv[3], out)) { std::printf("ERR write %s\n", argv[3]); return 5; }
    const double ms = std::chrono::duration<double, std::milli>(t1 - t0).count();
    std::printf("mode=%s blocks=%zu in=%zu out=%zu ms=%.3f\n",
                mode.c_str(), blocks, raw.size(), out.size(), ms);
    return 0;
}
