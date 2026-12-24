/* isla_entrada.c — mod minimo de Modtopia para la Isla Ensueno (stage 0xb) con
 * semilla y tema propios. Es el "minimo demostrable" de t_54d705f5: un unico
 * punto de hook (take_over en main+0x163de0, el generador) que sustituye la
 * semilla del dia (R+0xa1ec, u32) y el id de peluche del tema (R+0xa1f0, u16)
 * y deja que el generador del juego haga el resto. Un valor 0 no se escribe:
 * el campo se queda con lo que puso el juego.
 *
 * Medido en main 3.0.0 (build 24b7f2793553d9d274609fdd0db4b90f):
 *   0x163de0  pacibsp  (word 0xd503237f); x0 = estado R
 *   R+0xa1ec  semilla u32 (0x162924 la deriva del reloj; 0x164120 la lee en w6)
 *   R+0xa1f0  id de tema u16 = id de peluche (1565 Eevee ... 2497 Butterfree)
 *             (0xa68480 lo traduce a indice 1..31; un id raro salta la fase 1)
 *
 * Compilar (MSVC BuildTools, SDK 0.12.3 cacheada en build/runtime/sdk):
 *   cl /nologo /O2 /W3 /I build/runtime/sdk /LD demo/isla_entrada.c /Fe:isla_entrada.dll
 */
#include <modtopia/modtopia.h>

MT_DECLARE_MOD()

#define PUNTO_GENERADOR "isla_generar"
#define R_SEMILLA 0xa1ecu
#define R_TEMA    0xa1f0u

typedef struct Estado {
    const MtHost *h;
    MtMod *mod;
    uint32_t semilla;
    uint32_t tema;
    uint32_t avisos;
} Estado;

static int on_generar(MtHookCtx *ctx, void *user) {
    Estado *e = (Estado *)user;
    uint64_t R = e->h->reg_get(ctx, MT_REG_X0);
    if (!R) return MT_CONTINUE;
    uint32_t semilla = e->semilla;
    uint16_t tema = (uint16_t)(e->tema & 0xffffu);
    const char *s_semilla = "no-tocar";
    const char *s_tema = "no-tocar";
    if (semilla != 0) {
        int r1 = e->h->mem_write(R + R_SEMILLA, &semilla, sizeof semilla);
        s_semilla = (r1 == MT_OK) ? "ok" : "error";
    }
    if (tema != 0) {
        int r2 = e->h->mem_write(R + R_TEMA, &tema, sizeof tema);
        s_tema = (r2 == MT_OK) ? "ok" : "error";
    }
    if (e->avisos < 4) {
        e->avisos++;
        mt_logf(e->h, e->mod, MT_LOG_INFO,
                "isla_generar: R=%llx semilla=%u (%s) tema=%u (%s)",
                (unsigned long long)R, semilla, s_semilla, (unsigned)tema, s_tema);
    }
    return MT_CONTINUE; /* el generador del juego sigue con la semilla/tema nuevos */
}

MT_EXPORT int mod_init(const MtHost *host, MtMod *mod) {
    static Estado e;
    e.h = host;
    e.mod = mod;
    e.semilla = (uint32_t)host->config_number(mod, "semilla");
    e.tema = (uint32_t)host->config_number(mod, "tema");
    e.avisos = 0;
    if (host->hook(mod, PUNTO_GENERADOR, on_generar, &e) != MT_OK) {
        mt_logf(host, mod, MT_LOG_WARN,
                "el punto %s no esta construido en este binario (falta Set up)",
                PUNTO_GENERADOR);
        return MT_ERR;
    }
    mt_logf(host, mod, MT_LOG_INFO, "isla_generar listo: semilla=%u tema=%u",
            e.semilla, e.tema);
    return MT_OK;
}
