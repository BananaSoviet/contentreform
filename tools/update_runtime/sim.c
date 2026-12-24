/* Prueba en frio de la logica pura de update_runtime.c, sin Recompia.
 *
 * uso: update_runtime_sim.exe <update_plan.txt>  < estados
 * estados por stdin: area<TAB>hora<TAB>dia (uno por linea; '#' comenta)
 * salida por estado:
 *   STATE <n>
 *   ACTIVE <id,id | ->
 *   EVALS <id>=<n>;<id>=<n>
 *   SLOT <name_index>.<form>=<texto | ->
 */
#define CRF_RUNTIME_SIM
#include "update_runtime.c"

int main(int argc, char **argv) {
    char linea[512];
    int n = 0;
    if (argc < 2) {
        fprintf(stderr, "uso: sim <update_plan.txt> < estados (area<TAB>hora<TAB>dia)\n");
        return 2;
    }
    if (!plan_leer(argv[1])) {
        fprintf(stderr, "plan ilegible: %s\n", argv[1]);
        return 1;
    }
    while (fgets(linea, sizeof linea, stdin)) {
        char vals[3][32];
        size_t l = strlen(linea);
        while (l && (linea[l - 1] == '\n' || linea[l - 1] == '\r')) linea[--l] = 0;
        if (!l || linea[0] == '#') continue;
        char *c1 = strchr(linea, '\t');
        if (!c1) continue;
        *c1 = 0;
        char *c2 = strchr(c1 + 1, '\t');
        if (!c2) continue;
        *c2 = 0;
        snprintf(vals[SRC_AREA], 32, "%s", linea);
        snprintf(vals[SRC_CLOCK], 32, "%s", c1 + 1);
        snprintf(vals[SRC_DAY], 32, "%s", c2 + 1);
        reglas_paso(vals);
        n++;
        printf("STATE %d\n", n);
        printf("ACTIVE ");
        int hay = 0;
        for (int i = 0; i < g_nreglas; i++) {
            if (!g_reglas[i].activa) continue;
            printf("%s%s", hay ? "," : "", g_reglas[i].id);
            hay = 1;
        }
        if (!hay) printf("-");
        printf("\nEVALS ");
        for (int i = 0; i < g_nreglas; i++)
            printf("%s%s=%u", i ? ";" : "", g_reglas[i].id, g_reglas[i].evaluaciones);
        printf("\n");
        for (int h = 0; h < g_nhuecos; h++) {
            const char *w = hueco_querer(h);
            printf("SLOT %d.%d=%s\n", g_huecos[h].name_index, g_huecos[h].form, w ? w : "-");
        }
    }
    return 0;
}
