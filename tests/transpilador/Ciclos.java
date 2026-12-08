public class Ciclos {
    static int limite = 4;
    int tope = 3;

    static int bajar() {
        limite--;
        return limite;
    }

    int contar() {
        int vueltas = 0;
        for (int i = 0; i < tope; i++) {
            for (int j = i; j < this.tope; j++) {
                vueltas++;
            }
        }
        return vueltas;
    }

    public static void main(String[] args) {
        for (int i = 1; i <= 3; i++) {
            for (int j = 1; j <= 3; j++) {
                System.out.print(i * j + " ");
            }
            System.out.println();
        }
        for (int i = 10; i > 0; i -= 3) System.out.print(i + " ");
        for (int i = 5; i >= 0; i--) System.out.print(i + " ");
        for (int i = 0; i < 10; i = i + 4) System.out.print(i + " ");
        for (char c = 'a'; c <= 'e'; c++) System.out.print(c);
        System.out.println();

        int[][] m = new int[3][2 * 2];
        for (int i = 0; i < m.length; i++)
            for (int j = 0; j < m[i].length; j++)
                m[i][j] = i + j;
        int suma = 0;
        for (int[] fila : m) for (int v : fila) suma += v;
        System.out.println("suma " + suma);

        for (int i = 0; i < 10; i++) {
            if (i % 2 == 0) continue;
            if (i > 7) break;
            System.out.print(i + " ");
        }
        System.out.println();

        // el cuerpo mueve el contador: no puede ser un range
        for (int i = 0; i < 10; i++) {
            if (i == 3) { i += 4; continue; }
            System.out.print(i + " ");
        }
        System.out.println();
        // el limite cambia dentro del ciclo
        int n = 6;
        for (int i = 0; i < n; i++) { n--; System.out.print(i + ":" + n + " "); }
        System.out.println();
        for (int i = 0; i < limite; i++) System.out.print(bajar() + " ");
        System.out.println();

        int k;
        for (k = 0; k < 5; k++) { }
        System.out.println("k " + k);
        int p;
        for (p = 0; p < 2; p++) System.out.print("p" + p);
        for (p = 5; p < 7; p++) System.out.print("p" + p);
        System.out.println();

        int[] datos = {4, 8, 15, 16, 23, 42};
        int pos = -1;
        boolean hallado = false;
        for (int i = 0; i < datos.length && !hallado; i++) {
            if (datos[i] == 15) { hallado = true; pos = i; }
        }
        System.out.println("pos " + pos);
        for (int i = 1; i < 100; i *= 3) System.out.print(i + " ");
        for (double x = 0; x < 2; x += 0.5) System.out.print(x + " ");
        System.out.println();
        int w = 0;
        do { w++; if (w == 2) continue; System.out.print("w" + w + " "); } while (w < 4);
        for (;;) { w--; if (w < 0) break; }
        System.out.println(w);
        for (int i = 0; i < 3; i++) {
            int j = 0;
            while (j < 3) { j++; if (j == 2) break; }
            System.out.print(i + j + " ");
        }
        System.out.println(new Ciclos().contar());
        for (int i = 0; i < 4; i++) {
            for (int j = 0; j < 4 - i; j++) System.out.print(" ");
            for (int j = 0; j < 2 * i - 1; j++) System.out.print("*");
            System.out.println();
        }
    }
}
