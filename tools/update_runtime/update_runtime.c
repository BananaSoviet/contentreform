/* Runtime de Update de ContentReForm (componente que viaja en el .pkmod).
 *
 * Recompia compone el RomFS una sola vez al montar, asi que un paquete de
 * datos no puede cambiar a mitad de partida. Este mod de codigo Modtopia
 * (API 0.12; instalado Modtopia 0.12.3) reevalua en partida las condiciones
 * `when` + `update` que el kit compilo en `update_plan.txt`:
 *
 *   - estado vivo, con los mappings 3.0.0 de Recompia 0.25.5:
 *       area  <- evento `AreaEntered` (MtAreaData.area)
 *       hora  <- `Save.time_of_day` (float, segundos desde medianoche) en
 *                `*(SaveRoot) + 0x1400b04`, leido con mem_read
 *       dia   <- contador propio: 1 al cargar; +1 cuando el reloj retrocede
 *                mas de 600 s (medianoche o dormir)
 *   - cache por regla con la misma clave que `when.update_key` del kit: la
 *     regla solo se reevalua cuando cambia el estado de sus tasas;
 *   - efecto: el nombre del objeto. `Item::GetItemNameText(name_id, form)`
 *     devuelve el UTF-8 del hueco (fila = name_id, form = slot); el runtime
 *     escribe ahi el texto de la primera regla activa de ese hueco y
 *     restaura lo que habia (el valor que trae el payload) si ninguna lo esta.
 *     Solo escribe si el hueco mide lo que anoto el plan (`largo`), de modo
 *     que un id/slot mal mapeado no toca otra cadena: avisa y no escribe.
 *   - en pantalla: `draw_text` con estado + reglas activas y `notify` cuando
 *     cambia el conjunto activo.
 *
 * Sin hooks: `hooks built: 0` en la instalacion de Edu, y no hacen falta.
 * Dentro de CRF_RUNTIME_SIM se compila solo la logica pura (la usa
 * tools/update_runtime/sim.c para probarla en frio con un host de mentira).
 */
#ifdef CRF_RUNTIME_SIM
#include <stdint.h>
#else
#include <modtopia/modtopia.h>
#include <stdint.h>
#include <string.h>
#endif

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifndef CRF_RUNTIME_SIM
MT_DECLARE_MOD()
#endif

#define MAX_RULES 32
#define MAX_CLAUSES 8
#define MAX_ALTS 8
#define MAX_VAL 48
#define MAX_TOKEN 24
#define MAX_SOURCES 12
#define MAX_SLOTS 32
#define MAX_TEXT 128
#define MAX_ID 160
#define MAX_RATES 4

enum { SRC_AREA = 0, SRC_CLOCK = 1, SRC_DAY = 2 };
enum { RATE_DAY = 0, RATE_LOCATION = 1, RATE_TIME = 2 };
enum { OP_EQ = 0, OP_GE, OP_LE, OP_GT, OP_LT, OP_NE };

typedef struct {
    char token[MAX_TOKEN];
    int kind;
} Fuente;

typedef struct {
    int fuente;
    int op;
    char valor[MAX_VAL];
} Alt;

typedef struct {
    int n;
    Alt alts[MAX_ALTS];
} Clausula;

typedef struct {
    char id[MAX_ID];
    int rates[MAX_RATES];
    int nrates;
    Clausula clausulas[MAX_CLAUSES];
    int nclausulas;
    int name_index;
    int form;
    int largo;              /* bytes del hueco en el contenedor compilado, -1 si no se anoto */
    char texto[MAX_TEXT];
    char clave[MAX_ID];
    int tiene_clave;
    int activa;
    unsigned evaluaciones;
} Regla;

typedef struct {
    int name_index;
    int form;
    int largo;
} Hueco;

static Fuente g_fuentes[MAX_SOURCES];
static int g_nfuentes;
static Regla g_reglas[MAX_RULES];
static int g_nreglas;
static Hueco g_huecos[MAX_SLOTS];
static int g_nhuecos;

/* ------------------------------------------------------------------ valores */

/* entero decimal opcionalmente con signo; 1 si lo es */
static int es_entero(const char *s, long *out) {
    const char *p = s;
    if (*p == '-' || *p == '+') p++;
    if (!*p) return 0;
    for (; *p; p++)
        if (*p < '0' || *p > '9') return 0;
    *out = strtol(s, NULL, 10);
    return 1;
}

/* "HH:MM" 00:00..23:59; 1 si lo es */
static int es_hora(const char *s, long *out) {
    if (strlen(s) != 5 || s[2] != ':') return 0;
    if (s[0] < '0' || s[0] > '2' || s[1] < '0' || s[1] > '9' ||
        s[3] < '0' || s[3] > '5' || s[4] < '0' || s[4] > '9') return 0;
    int h = (s[0] - '0') * 10 + (s[1] - '0'), m = (s[3] - '0') * 10 + (s[4] - '0');
    if (h > 23 || m > 59) return 0;
    *out = h * 60 + m;
    return 1;
}

static int comparar(const char *a, int op, const char *b) {
    long x = 0, y = 0;
    int c;
    if (es_entero(a, &x) && es_entero(b, &y)) {
        c = x < y ? -1 : (x > y ? 1 : 0);
    } else if (es_hora(a, &x) && es_hora(b, &y)) {
        c = x < y ? -1 : (x > y ? 1 : 0);
    } else {
        c = strcmp(a, b);
    }
    switch (op) {
    case OP_EQ: return c == 0;
    case OP_NE: return c != 0;
    case OP_GE: return c >= 0;
    case OP_LE: return c <= 0;
    case OP_GT: return c > 0;
    case OP_LT: return c < 0;
    default: return 0;
    }
}

static int coincide(const char *actual, const Alt *alt) {
    return comparar(actual, alt->op, alt->valor);
}

/* ------------------------------------------------------------- parseo plan */

static int separar(char *s, char *campos[], int max) {
    int n = 0;
    char *p = s;
    while (n < max) {
        campos[n++] = p;
        char *t = strchr(p, '\t');
        if (!t) break;
        *t = 0;
        p = t + 1;
    }
    return n;
}

static int fuente_de_token(const char *token) {
    for (int i = 0; i < g_nfuentes; i++)
        if (!strcmp(g_fuentes[i].token, token)) return i;
    return -1;
}

static int kind_de(const char *nombre) {
    if (!strcmp(nombre, "area")) return SRC_AREA;
    if (!strcmp(nombre, "clock")) return SRC_CLOCK;
    if (!strcmp(nombre, "day")) return SRC_DAY;
    return -1;
}

static int rate_de(const char *nombre) {
    if (!strcmp(nombre, "OnDayStart")) return RATE_DAY;
    if (!strcmp(nombre, "OnLocationChange")) return RATE_LOCATION;
    if (!strcmp(nombre, "OnTimeChange")) return RATE_TIME;
    return -1;
}

/* "zona=4|12;hora=>=18:00" -> clausulas; 0 si esta mal formada */
static int parse_cond(char *cond, Regla *r) {
    char *cl = cond;
    r->nclausulas = 0;
    while (cl && *cl) {
        char *fin = strchr(cl, ';');
        if (fin) *fin = 0;
        char *eq = strchr(cl, '=');
        if (!eq || r->nclausulas >= MAX_CLAUSES) return 0;
        *eq = 0;
        int f = fuente_de_token(cl);
        if (f < 0) return 0;
        int kind = g_fuentes[f].kind;
        Clausula *c = &r->clausulas[r->nclausulas++];
        c->n = 0;
        char *alt = eq + 1;
        while (alt && *alt) {
            char *bar = strchr(alt, '|');
            if (bar) *bar = 0;
            if (c->n >= MAX_ALTS) return 0;
            Alt *a = &c->alts[c->n++];
            a->fuente = kind;
            const char *v = alt;
            a->op = OP_EQ;
            if (!strncmp(v, ">=", 2)) a->op = OP_GE, v += 2;
            else if (!strncmp(v, "<=", 2)) a->op = OP_LE, v += 2;
            else if (!strncmp(v, "!=", 2)) a->op = OP_NE, v += 2;
            else if (!strncmp(v, "==", 2)) a->op = OP_EQ, v += 2;
            else if (!strncmp(v, ">", 1)) a->op = OP_GT, v += 1;
            else if (!strncmp(v, "<", 1)) a->op = OP_LT, v += 1;
            if (strlen(v) >= MAX_VAL) return 0;
            snprintf(a->valor, sizeof a->valor, "%s", v);
            alt = bar ? bar + 1 : NULL;
        }
        if (!c->n) return 0;
        cl = fin ? fin + 1 : NULL;
    }
    return r->nclausulas > 0;
}

static void huecos_armar(void) {
    g_nhuecos = 0;
    for (int i = 0; i < g_nreglas; i++) {
        int ya = 0;
        for (int j = 0; j < g_nhuecos; j++)
            if (g_huecos[j].name_index == g_reglas[i].name_index &&
                g_huecos[j].form == g_reglas[i].form) ya = 1;
        if (!ya && g_nhuecos < MAX_SLOTS) {
            Hueco *h = &g_huecos[g_nhuecos++];
            h->name_index = g_reglas[i].name_index;
            h->form = g_reglas[i].form;
            h->largo = g_reglas[i].largo;
        }
    }
}

/* 1 si la linea se entendio (o es comentario/vacia); 0 si esta mal */
static int plan_linea(char *linea) {
    size_t n = strlen(linea);
    while (n && (linea[n - 1] == '\n' || linea[n - 1] == '\r')) linea[--n] = 0;
    if (!n || linea[0] == '#') return 1;
    char *campos[10];
    int nc = separar(linea, campos, 10);
    if (!strcmp(campos[0], "source")) {
        if (nc != 3 || g_nfuentes >= MAX_SOURCES) return 0;
        int kind = kind_de(campos[2]);
        if (kind < 0 || strlen(campos[1]) >= MAX_TOKEN) return 0;
        snprintf(g_fuentes[g_nfuentes].token, sizeof g_fuentes[0].token, "%s", campos[1]);
        g_fuentes[g_nfuentes].kind = kind;
        g_nfuentes++;
        return 1;
    }
    if (!strcmp(campos[0], "rule")) {
        if (nc != 8 || g_nreglas >= MAX_RULES) return 0;
        Regla *r = &g_reglas[g_nreglas];
        memset(r, 0, sizeof *r);
        snprintf(r->id, sizeof r->id, "%s", campos[1]);
        r->nrates = 0;
        char *rt = campos[2];
        while (rt && *rt) {
            char *coma = strchr(rt, ',');
            if (coma) *coma = 0;
            int rate = rate_de(rt);
            if (rate < 0 || r->nrates >= MAX_RATES) return 0;
            r->rates[r->nrates++] = rate;
            rt = coma ? coma + 1 : NULL;
        }
        if (!r->nrates) return 0;
        if (!parse_cond(campos[3], r)) return 0;
        r->name_index = atoi(campos[4]);
        r->form = atoi(campos[5]);
        r->largo = atoi(campos[6]);
        if (r->name_index <= 0 || r->form < 0 || r->form >= 6) return 0;
        snprintf(r->texto, sizeof r->texto, "%s", campos[7]);
        g_nreglas++;
        return 1;
    }
    return 0;
}

static int plan_leer(const char *ruta) {
    FILE *f = fopen(ruta, "rb");
    if (!f) return 0;
    char linea[1024];
    int ok = 1, magic = 0;
    while (fgets(linea, sizeof linea, f)) {
        if (!magic && !strncmp(linea, "# crf-update-plan 1", 19)) { magic = 1; continue; }
        if (!plan_linea(linea)) { ok = 0; break; }
    }
    fclose(f);
    if (!ok || !magic || !g_nreglas) return 0;
    huecos_armar();
    return 1;
}

/* --------------------------------------------------------------- evaluacion */

/* clave de la regla: el estado de sus tasas, igual que when.update_key */
static void regla_clave(const Regla *r, char vals[3][32], char *out, size_t n) {
    size_t usado = 0;
    out[0] = 0;
    for (int i = 0; i < r->nrates; i++) {
        int kind = r->rates[i] == RATE_DAY ? SRC_DAY :
                   (r->rates[i] == RATE_LOCATION ? SRC_AREA : SRC_CLOCK);
        int w = snprintf(out + usado, n - usado, "%s%s", i ? "|" : "", vals[kind]);
        if (w < 0 || (size_t)w >= n - usado) break;
        usado += (size_t)w;
    }
}

static int regla_cumple(const Regla *r, char vals[3][32]) {
    for (int i = 0; i < r->nclausulas; i++) {
        const Clausula *c = &r->clausulas[i];
        int alguna = 0;
        for (int j = 0; j < c->n && !alguna; j++)
            alguna = coincide(vals[c->alts[j].fuente], &c->alts[j]);
        if (!alguna) return 0;
    }
    return 1;
}

/* un paso de estado: reevalua solo las reglas cuya clave cambio */
static void reglas_paso(char vals[3][32]) {
    for (int i = 0; i < g_nreglas; i++) {
        Regla *r = &g_reglas[i];
        char clave[MAX_ID];
        regla_clave(r, vals, clave, sizeof clave);
        if (!r->tiene_clave || strcmp(clave, r->clave) != 0) {
            snprintf(r->clave, sizeof r->clave, "%s", clave);
            r->tiene_clave = 1;
            r->evaluaciones++;
            r->activa = regla_cumple(r, vals);
        }
    }
}

/* texto que toca en el hueco `h`: la primera regla activa, o NULL (el del paquete) */
static const char *hueco_querer(int h) {
    for (int i = 0; i < g_nreglas; i++) {
        const Regla *r = &g_reglas[i];
        if (r->activa && r->name_index == g_huecos[h].name_index &&
            r->form == g_huecos[h].form) return r->texto;
    }
    return NULL;
}

/* ==================================================================== host */
#ifndef CRF_RUNTIME_SIM

/* mappings/3.0.0.toml de Recompia 0.25.5 (Save.time_of_day, campos [fields]) */
#define OFF_TIME_OF_DAY 0x1400b04u
#define FRAMES_AVISO 5.0

typedef struct {
    uint64_t ptr;
    unsigned char orig[MAX_TEXT];
    int largo_orig;
    int listo;
    int bloqueado;
    int aplicado;          /* 0 nada, 1 texto del runtime, 2 restaurado */
    char puesto[MAX_TEXT];
} Ranura;

static const MtHost *H;
static MtMod *M;
static uint64_t g_save_root;      /* direccion de SaveRoot (puntero al save cargado) */
static uint64_t g_get_name;       /* Item::GetItemNameText */
static Ranura g_ranuras[MAX_SLOTS];
static int g_cargado;
static int g_area = -1;
static int g_dia = 1;
static float g_prev;
static int g_hay_reloj;
static int g_avisado_plan;
static char g_ultimas[MAX_ID * 2];

static void aviso(const char *texto) {
    if (g_avisado_plan) return;
    g_avisado_plan = 1;
    mt_logf(H, M, MT_LOG_WARN, "Update: %s", texto);
}

static int leer_estado(char vals[3][32]) {
    uint64_t root = 0;
    float secs = 0;
    if (!g_save_root) return 0;
    if (H->mem_read(g_save_root, &root, 8) != MT_OK || !root) return 0;
    if (H->mem_read(root + OFF_TIME_OF_DAY, &secs, 4) != MT_OK) return 0;
    if (!(secs >= 0.0f && secs < 86400.0f)) return 0;   /* NaN o fuera de rango */
    int hh = (int)(secs / 3600.0f), mm = (int)(secs / 60.0f) % 60;
    if (hh > 23) hh = 23;
    if (mm > 59) mm = 59;
    snprintf(vals[SRC_CLOCK], 32, "%02d:%02d", hh, mm);
    snprintf(vals[SRC_AREA], 32, "%d", g_area);
    if (g_hay_reloj && secs < g_prev - 600.0f) g_dia++;
    g_prev = secs;
    g_hay_reloj = 1;
    snprintf(vals[SRC_DAY], 32, "%d", g_dia);
    return 1;
}

/* 1 si la ranura esta capturada y cuadra con el largo del plan */
static int ranura_lista(Ranura *r, int h) {
    if (r->listo) return !r->bloqueado;
    if (r->bloqueado) return 0;
    if (!g_get_name) {
        mt_logf(H, M, MT_LOG_WARN, "Update: Item::GetItemNameText no esta en los mappings");
        r->bloqueado = 1;
        return 0;
    }
    MtCall c;
    memset(&c, 0, sizeof c);
    c.x[0] = (uint64_t)g_huecos[h].name_index;
    c.x[1] = (uint64_t)g_huecos[h].form;
    if (H->call_guest(g_get_name, &c) != MT_OK) {
        mt_logf(H, M, MT_LOG_WARN, "Update: la llamada a Item::GetItemNameText fallo");
        r->bloqueado = 1;
        return 0;
    }
    uint64_t ptr = c.x[0];
    if (!ptr) {
        mt_logf(H, M, MT_LOG_WARN, "Update: Item::GetItemNameText(%d, %d) devolvio 0",
                g_huecos[h].name_index, g_huecos[h].form);
        r->bloqueado = 1;
        return 0;
    }
    unsigned char buf[MAX_TEXT];
    if (H->mem_read(ptr, buf, MAX_TEXT) != MT_OK) {
        mt_logf(H, M, MT_LOG_WARN, "Update: la direccion %llu del nombre no se puede leer",
                (unsigned long long)ptr);
        r->bloqueado = 1;
        return 0;
    }
    int n = 0;
    while (n < MAX_TEXT && buf[n]) n++;
    if (n >= MAX_TEXT) {
        aviso("nombre mas largo que la ventana de captura");
        r->bloqueado = 1;
        return 0;
    }
    r->ptr = ptr;
    memcpy(r->orig, buf, (size_t)n + 1);
    r->largo_orig = n;
    r->listo = 1;
    mt_logf(H, M, MT_LOG_INFO,
            "Update: hueco nameIndex=%d form=%d en %llu, mide %d bytes (plan: %d)",
            g_huecos[h].name_index, g_huecos[h].form, (unsigned long long)ptr, n,
            g_huecos[h].largo);
    if (g_huecos[h].largo >= 0 && n != g_huecos[h].largo) {
        mt_logf(H, M, MT_LOG_WARN,
                "Update: el hueco mide %d y el plan dice %d: no se toca (id o slot mal mapeados)",
                n, g_huecos[h].largo);
        r->bloqueado = 1;
        return 0;
    }
    return 1;
}

static void ranura_poner(Ranura *r, int h, const char *texto) {
    int n = (int)strlen(texto);
    if (n > r->largo_orig) {
        mt_logf(H, M, MT_LOG_WARN,
                "Update: \"%s\" (%d B) no cabe en el hueco nameIndex=%d form=%d (%d B): no se escribe",
                texto, n, g_huecos[h].name_index, g_huecos[h].form, r->largo_orig);
        r->bloqueado = 1;
        return;
    }
    if (H->mem_write(r->ptr, texto, (size_t)n) != MT_OK ||
        H->mem_write(r->ptr + (uint64_t)n, "", 1) != MT_OK) {
        mt_logf(H, M, MT_LOG_WARN, "Update: no se pudo escribir el nombre (nameIndex=%d form=%d)",
                g_huecos[h].name_index, g_huecos[h].form);
        return;
    }
    memcpy(r->puesto, texto, (size_t)n + 1);
    r->aplicado = 1;
    mt_logf(H, M, MT_LOG_INFO, "Update: nameIndex=%d form=%d -> \"%s\"",
            g_huecos[h].name_index, g_huecos[h].form, texto);
}

static void ranura_restaurar(Ranura *r, int h) {
    if (H->mem_write(r->ptr, r->orig, (size_t)r->largo_orig + 1) != MT_OK) {
        mt_logf(H, M, MT_LOG_WARN, "Update: no se pudo restaurar el nombre (nameIndex=%d form=%d)",
                g_huecos[h].name_index, g_huecos[h].form);
        return;
    }
    r->puesto[0] = 0;
    r->aplicado = 2;
    mt_logf(H, M, MT_LOG_INFO, "Update: nameIndex=%d form=%d vuelve al valor del paquete",
            g_huecos[h].name_index, g_huecos[h].form);
}

static void aplicar(void) {
    for (int h = 0; h < g_nhuecos; h++) {
        Ranura *r = &g_ranuras[h];
        const char *want = hueco_querer(h);
        if (!want) {
            if (r->aplicado == 1) ranura_restaurar(r, h);
            continue;
        }
        if (r->aplicado == 1 && strcmp(r->puesto, want) == 0) continue;
        if (!ranura_lista(r, h)) continue;
        ranura_poner(r, h, want);
    }
}

static void avisar_activas(void) {
    char buf[MAX_ID * 2];
    size_t usado = 0;
    buf[0] = 0;
    for (int i = 0; i < g_nreglas; i++) {
        if (!g_reglas[i].activa) continue;
        int w = snprintf(buf + usado, sizeof buf - usado, "%s%s", usado ? ", " : "",
                         g_reglas[i].id);
        if (w < 0 || (size_t)w >= sizeof buf - usado) break;
        usado += (size_t)w;
    }
    if (!strcmp(buf, g_ultimas)) return;
    snprintf(g_ultimas, sizeof g_ultimas, "%s", buf);
    mt_logf(H, M, MT_LOG_INFO, "Update: activas: %s", buf[0] ? buf : "(ninguna)");
    if (buf[0] && MT_HOST_HAS(H, notify))
        H->notify(M, buf, FRAMES_AVISO);
}

static void dibujar(char vals[3][32]) {
    if (!MT_HOST_HAS(H, draw_text)) return;
    char linea[256];
    snprintf(linea, sizeof linea, "Update  zona=%s  hora=%s  dia=%s  %s",
             vals[SRC_AREA], vals[SRC_CLOCK], vals[SRC_DAY],
             g_ultimas[0] ? g_ultimas : "(ninguna regla activa)");
    H->draw_text(M, 24.0f, 24.0f, 22.0f, 0xffffffffu, linea);
}

static int on_frame(MtMod *mod, const MtEvent *ev, void *user) {
    char vals[3][32];
    (void)ev;
    (void)user;
    if (!g_cargado) return MT_EVENT_CONTINUE;
    if (!leer_estado(vals)) return MT_EVENT_CONTINUE;
    reglas_paso(vals);
    avisar_activas();
    aplicar();
    dibujar(vals);
    return MT_EVENT_CONTINUE;
}

static int on_loaded(MtMod *mod, const MtEvent *ev, void *user) {
    (void)mod;
    (void)ev;
    (void)user;
    g_cargado = 1;
    g_dia = 1;
    g_hay_reloj = 0;
    return MT_EVENT_CONTINUE;
}

static int on_area(MtMod *mod, const MtEvent *ev, void *user) {
    const MtAreaData *a = ev->data;
    (void)mod;
    (void)user;
    if (a) {
        g_area = a->area;
        mt_logf(H, M, MT_LOG_INFO, "Update: area %d", g_area);
    }
    return MT_EVENT_CONTINUE;
}

MT_EXPORT int mod_init(const MtHost *host, MtMod *mod) {
    H = host;
    M = mod;
    if (strcmp(host->game_version, "3.0.0")) {
        mt_logf(host, mod, MT_LOG_WARN,
                "Update runtime: hecho para 3.0.0 (mappings de Save), esto es %s",
                host->game_version);
        return MT_ERR;
    }
    char ruta[2048];
    snprintf(ruta, sizeof ruta, "%s/update_plan.txt", host->mod_dir(mod));
    if (!plan_leer(ruta)) {
        mt_logf(host, mod, MT_LOG_ERROR, "Update runtime: no se pudo leer %s", ruta);
        return MT_ERR;
    }
    g_save_root = host->resolve(mod, "SaveRoot");
    g_get_name = host->resolve(mod, "Item::GetItemNameText");
    if (!g_save_root || !g_get_name) {
        mt_logf(host, mod, MT_LOG_WARN,
                "Update runtime: faltan mappings (SaveRoot=%llu Item::GetItemNameText=%llu)",
                (unsigned long long)g_save_root, (unsigned long long)g_get_name);
        return MT_ERR;
    }
    host->subscribe(mod, "SaveLoaded", MT_PRIORITY_NORMAL, on_loaded, NULL);
    host->subscribe(mod, "AreaEntered", MT_PRIORITY_NORMAL, on_area, NULL);
    host->subscribe(mod, "FrameStart", MT_PRIORITY_NORMAL, on_frame, NULL);
    mt_logf(host, mod, MT_LOG_INFO,
            "Update runtime: %d reglas, %d huecos, %d fuentes",
            g_nreglas, g_nhuecos, g_nfuentes);
    return MT_OK;
}

#endif /* !CRF_RUNTIME_SIM */
