public class Ordenamiento {

    static void burbuja(int[] datos) {
        int n = datos.length;
        boolean cambio = true;
        while (cambio) {
            cambio = false;
            for (int i = 0; i < n - 1; i++) {
                if (datos[i] > datos[i + 1]) {
                    int temporal = datos[i];
                    datos[i] = datos[i + 1];
                    datos[i + 1] = temporal;
                    cambio = true;
                }
            }
            n--;
        }
    }

    static int buscar(int[] datos, int valor) {
        int bajo = 0;
        int alto = datos.length - 1;
        while (bajo <= alto) {
            int medio = (bajo + alto) / 2;
            if (datos[medio] == valor) {
                return medio;
            }
            if (datos[medio] < valor) {
                bajo = medio + 1;
            } else {
                alto = medio - 1;
            }
        }
        return -1;
    }

    static String unir(int[] datos) {
        String texto = "";
        for (int dato : datos) {
            texto += dato + " ";
        }
        return texto;
    }

    public static void main(String[] args) {
        int[] datos = {42, 7, 19, 3, 25, 11};
        System.out.println("Antes:   " + unir(datos));
        burbuja(datos);
        System.out.println("Despues: " + unir(datos));
        System.out.println("El 19 esta en la posicion " + buscar(datos, 19));
        System.out.println("El 8 esta en la posicion " + buscar(datos, 8));
    }
}
