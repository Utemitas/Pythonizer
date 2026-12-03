public class Calificaciones {

    static double promedio(int[] notas) {
        double suma = 0;
        for (int i = 0; i < notas.length; i++) {
            suma += notas[i];
        }
        return suma / notas.length;
    }

    static int mayor(int[] notas) {
        int max = notas[0];
        for (int nota : notas) {
            if (nota > max) {
                max = nota;
            }
        }
        return max;
    }

    static String letra(int nota) {
        if (nota >= 90) {
            return "A";
        } else if (nota >= 80) {
            return "B";
        } else if (nota >= 70) {
            return "C";
        }
        return "NA";
    }

    public static void main(String[] args) {
        int[] notas = {95, 82, 74, 60, 89};
        for (int nota : notas) {
            System.out.println(nota + " -> " + letra(nota));
        }
        System.out.println("Promedio: " + promedio(notas));
        System.out.println("Mayor: " + mayor(notas));
    }
}
