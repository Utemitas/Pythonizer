public class Aritmetica {
    private double total = 10;
    private int piezas = 17;
    private static int grupos = 5;
    private double[] pesos = {1, 2, 4};

    static double mitad(double valor) {
        return valor / 2;
    }

    static double doble(int valor) {
        return valor * 2;
    }

    static int promedio(int a, int b) {
        return (a + b) / 2;
    }

    public void campos() {
        System.out.println(total / 4);
        System.out.println(this.total / 4);
        System.out.println(piezas / 4);
        System.out.println(piezas % 4);
        System.out.println(piezas / grupos);
        System.out.println(pesos[0] / pesos[2]);
        piezas /= 2;
        total /= 4;
        System.out.println(piezas + " y " + total);
    }

    public static void main(String[] args) {
        System.out.println(7 / 2);
        System.out.println(-7 / 2);
        System.out.println(7 / -2);
        System.out.println(-7 % 2);
        System.out.println(7 % -2);
        System.out.println(7.0 / 2);
        System.out.println(-7.5 % 2);

        int a = 7;
        int b = 2;
        double d = a / b;
        System.out.println(d);
        System.out.println((double) a / b);
        System.out.println(a / (double) b);
        System.out.println(a / b * 1.5);
        System.out.println("Cociente " + a / b + ", resto " + a % b);

        double suma = 0;
        suma += 7;
        System.out.println(suma);
        System.out.println(suma / 2);
        suma /= 2;
        System.out.println(suma);
        suma = a;
        System.out.println(suma);

        System.out.println(mitad(7));
        System.out.println(mitad(a));
        System.out.println(doble(a));
        System.out.println(promedio(a, 10));
        System.out.println(promedio(a, 10) / 3);

        System.out.println((int) 3.9);
        System.out.println((int) -3.9);
        double c = -2.5;
        System.out.println((int) c + 10);
        System.out.println((int) (a / 2.0));

        int x = 10;
        x /= 4;
        System.out.println(x);
        x %= 2;
        System.out.println(x);
        int y = 10;
        y *= 1.25;
        System.out.println(y);
        y += 0.9;
        System.out.println(y);
        double z = 10;
        z /= 4;
        System.out.println(z);

        int[] datos = {10, 20, 30, 40, 50};
        int bajo = 0;
        int alto = datos.length - 1;
        System.out.println(datos[(bajo + alto) / 2]);
        System.out.println(datos[datos.length / 2] / 7);
        datos[1] /= 3;
        System.out.println(datos[1]);

        double[] medidas = new double[2];
        medidas[0] = 3;
        medidas[1] = a / b;
        for (double medida : medidas) {
            System.out.println(medida / 2);
        }

        double mayor = a > b ? a : 0.5;
        System.out.println(mayor);

        int digitos = 0;
        int numero = 90210;
        while (numero > 0) {
            digitos += numero % 10;
            numero /= 10;
        }
        System.out.println("Suma de digitos: " + digitos);

        try {
            System.out.println(a / (b - 2));
        } catch (ArithmeticException e) {
            System.out.println("Error: " + e.getMessage());
        }

        Aritmetica objeto = new Aritmetica();
        objeto.campos();
        largos(-9007199254740993L, 2);
    }

    static void largos(long a, long b) {
        System.out.println(a / b + " " + a % b + " " + (a - 2) / 1);
    }
}
