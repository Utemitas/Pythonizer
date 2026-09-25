
public class test4 {

    public static void main(String[] args) {

        final int decimal = 12345;
        final int hexadecimal = 0x1A;
        final int octal = 0755;
        final int binario = 0b1101;

        long grande = 9876543210L;
        float flotante = 3.1415f;
        double cientifico1 = 6.02e23;
        double cientifico2 = 1.5E-4;

        char letra = 'A';
        char salto = '\n';
        char comilla = '\'';

        String texto = "Hola \"Java\"";
        String ruta = "C:\\Users\\Test";

        int x = 10;
        int y = 20;

        if (x < y && y != 0) {
            System.out.println("x es menor que y");
        }

        if (x == 10 || y == 10) {
            System.out.println("Se cumple una condicion");
        }

        if (!(x > y)) {
            System.out.println("Negacion logica");
        }

        x += 5;
        y -= 2;
        x *= 2;
        y /= 3;
        x %= 4;

        x++;
        y--;

        int izquierda = x << 2;
        int derecha = y >> 1;
        int sinSigno = y >>> 1;

        int bitAnd = x & y;
        int bitOr = x | y;
        int bitXor = x ^ y;
        int complemento = ~x;

        Object objeto = new Object();

        if (objeto instanceof Object) {
            System.out.println("Es un objeto");
        }

        int resultado = (x > y) ? x : y;

        switch (resultado) {
            case 10:
                System.out.println("Diez");
                break;

            case 20:
                System.out.println("Veinte");
                break;

            default:
                System.out.println("Otro valor");
                break;
        }

        try {
            int division = 100 / x;
            System.out.println(division);
        } catch (Exception error) {
            System.out.println("Error");
        } finally {
            System.out.println("Proceso terminado");
        }

        return;
    }
}
