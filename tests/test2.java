import java.util.Scanner;

public class test2 {

    public static void main(String[] args) {
        int contador = 0;
        int limite = 10;
        float promedio = 0.0;
        String nombre = "Compiladores";
        boolean activo = true;

        int[] numeros = {1, 2, 3, 4, 5};
        int suma = 0;

        for (int i = 0; i < numeros.length; i++) {
            suma = suma + numeros[i];
        }

        if (suma > 10 && activo) {
            promedio = suma / numeros.length;
            System.out.println("La suma es mayor a 10");
        } else if (suma == 10) {
            System.out.println("La suma es exactamente 10");
        } else {
            System.out.println("La suma es menor a 10");
        }

        while (contador < limite) {
            contador = contador + 1;
            if (contador % 2 == 0) {
                continue;
            }
            System.out.println("Contador impar: " + contador);
        }

        // Este es un comentario de una linea
        /* Este es un
           comentario de varias lineas */

        try {
            int resultado = suma / contador;
            System.out.println(resultado);
        } catch (ArithmeticException e) {
            System.out.println("Error: division entre cero");
        }

        System.out.println(nombre + " - promedio: " + promedio);
    }
}