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

        // ---- Numero mal formado a proposito ----
        int malPegado = 45xyz;
        int octalMalo = 0192;            // 9 no es octal valido
        int binMalo = 0b1012;            // 2 no es binario valido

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

        // ---- Comentario de bloque sin cerrar (a proposito, para probar error) ----
        /* este comentario nunca se cierra
        int fantasma = 1;

        // ---- Cadenas ----
        String s1 = "linea con escape \t tab y \\ backslash";
        String s2 = "cadena sin cerrar
        String s3 = "unicode \u00E9\u00F1 dentro de cadena";

        // ---- Caracteres ----
        char c1 = '\n';
        char c2 = '\u0041';
        char c3 = 'ab';          // mal formado
        char c4 = '';            // vacio, mal formado
        char c5 = '\9';          // escape octal invalido de un digito raro

        // ---- Identificadores especiales ----
        int $dinero = 100;
        int _privado = 200;
        int Ñoño = 300;
        int café = 400;
        int Москва = 500;
        int 東京 = 600;

        // ---- Caracteres invalidos sueltos ----
        €
        ~
        `
        ¡hola!

        // ---- Operadores compuestos y de bits ----
        int x = 10, y = 20, z;
        z = x++ + --y;
        z += x -= y *= 2;
        z = (x << 2) >> 1;
        z = (x >>> 1) | (y & 3) ^ (~x);
        boolean b1 = (x < y) && (y >= 10) || !(x == y);
        boolean b2 = (x != y) ? true : false;

        // ---- Nuevo operador de flecha / referencia de metodo (solo lexico) ----
        Runnable r = () -> System.out.println("lambda");
        String metodo = String::valueOf;

        // ---- Punto, elipsis y otros ----
        double pi = 3.14159;
        int suma = sumar(1, 2, 3);
        Object o = null;
        int[] arreglo = {1, 2, 3};
        var lista = arreglo[0];

        // ---- Palabra reservada mal usada como identificador (error semantico, no lexico) ----
        int class = 5;

        System.out.println(z + suma + pi);
    }

    static int sumar(int... numeros) {
        int total = 0;
        for (int n : numeros) {
            total += n;
        }
        return total;
    }
}