public class test6{

    // Constantes y campos con distintos tipos numericos
    static final int MAX_INTENTOS = 5;
    static double factorGlobal = 0.001d;
    static long semilla = 0xCAFEBABEL;

    public static void main(String[] args) {
        // ---- Enteros en varias bases, con guion bajo ----
        int decimal1 = 1_000_000;
        int decimal2 = 007;        
        int hexMin = 0x0;
        int hexMax = 0XFFFF_FFFF;
        int binMin = 0b0;
        int binMax = 0B1111_0000;
        long largoNegativoSufijo = 123456789l;   // sufijo l minuscula

        // ---- Numeros bien formados (antes mal formados a proposito) ----
        int bienPegado = 45;
        int octalBueno = 0172;           // solo digitos octales (0-7)
        int binBueno = 0b1010;           // solo digitos binarios (0-1)

        /* Bloque de comentario
           con varias lineas
           y simbolos raros dentro: @#$%^&*
        */

        // ---- Flotantes, dobles, notacion cientifica y hexfloat ----
        float f1 = 5.f;
        float f2 = .5f;
        double d1 = 5.;
        double d2 = 5e10;
        double d3 = 5E-3d;
        double d4 = 0x1p10;
        float d5 = 0x1.4p3f;

        // ---- Comentario de bloque cerrado correctamente ----
        /* este comentario ya se cierra */
        int fantasma = 1;

        // ---- Cadenas ----
        String s1 = "linea con escape \t tab y \\ backslash";
        String s2 = "cadena ya cerrada";
        String s3 = "unicode \u00E9\u00F1 dentro de cadena";

        // ---- Caracteres ----
        char c1 = '\n';
        char c2 = '\u0041';
        char c3 = 'a';           // un solo caracter
        char c4 = ' ';           // espacio en lugar de vacio
        char c5 = '\0';          // escape octal valido

        // ---- Identificadores especiales ----
        int $dinero = 100;
        int _privado = 200;
        int Ñoño = 300;
        int café = 400;
        int Москва = 500;
        int 東京 = 600;

        // ---- Operadores compuestos y de bits ----
        int x = 10, y = 20, z;
        z = x++ + --y;
        z += x -= y *= 2;
        z = (x << 2) >> 1;
        z = (x >>> 1) | (y & 3) ^ (~x);
        boolean b1 = (x < y) && (y >= 10) || !(x == y);
        boolean b2 = (x != y) ? true : false;

        // ---- Llamada a metodo en lugar de lambda / referencia de metodo ----
        System.out.println("lambda");
        String metodo = String.valueOf(z);

        // ---- Punto, elipsis y otros ----
        double pi = 3.14159;
        int suma = sumar(new int[] {1, 2, 3});
        Object o = null;
        int[] arreglo = {1, 2, 3};
        int lista = arreglo[0];

        // ---- Identificador valido en lugar de la palabra reservada class ----
        int clase = 5;

        System.out.println(z + suma + pi);
    }

    static int sumar(int[] numeros) {
        int total = 0;
        for (int n : numeros) {
            total += n;
        }
        return total;
    }
}