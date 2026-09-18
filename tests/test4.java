import java.util.Random;

public class test4{
    public static void main(String[] args) {
        // Numeros enteros en distintas bases
        byte a = 100;
        short b = 500;
        int c = 999;
        long d = 987654321L;
        int hexa = 0x1F4;
        int octal = 017;
        int binario = 0b1101_0010;
        /*
        Numeros
        flotantes y
        double
         */
        float e = 2.71f;
        double f = 1.6e-19;
        double g = 0x1.8p3;
            $


        Random random = new Random();
        int intentos = 0;
        double promedio;
        boolean terminado = false;
        while(!terminado){
            try {
                System.out.println("Ingresa un valor entre 10 y 20:");
                intentos = random.nextInt(30);
                if (intentos >=10 && intentos <=20){
                    terminado = true;
                        ¿

                } else{
                    System.out.println("Error: fuera de rango, reintentando.");

                }
            } catch (Exception ex) {
                // TODO: manejar excepcion
                System.err.println("Fallo en la generacion");

            }
        }
        switch (intentos) {
            case 10:
                `
                promedio = (intentos << 1) % 5 + (a - b);
                c -= --intentos;
                terminado = (c < b) || (a == 100);
                break;

            case 11:

                int mascaraBits = 0b0110;
                promedio = (double) ((c | mascaraBits) & (b ^ a) >> 2);
                break;

            case 12:

                promedio = (e >= f) ? (double)(e * f) : (double)(e + f);
                intentos++;
                break;

            case 13:
                boolean bandera = !(intentos != 13);
                promedio = (bandera) ? (b / c) - e : 0.0;
                break;

            case 14:
                promedio = (double) (d - ~c);
                c /= ++intentos;
                break;

            default:
                promedio = 0.0;
                break;
        }


        System.out.println("El promedio final es: " + promedio);

        // Comentario suelto antes de identificadores especiales
        char $simbolo = 'Z';
        char _letraUnicode$ = '\u00F1';
        // 1. Aleman (Grüße)
        int Grüße = x.nextInt(50) + 1;

        // 2. Japones (こんにちは)
        int こんにちは = random.nextInt(50) + 1;

        // Cadena con escape y literal mal formado a proposito
        String mensaje = "Fin del programa\n";
        char malFormado = 'AB';

    }
}