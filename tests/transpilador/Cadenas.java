import java.io.BufferedReader;
import java.io.BufferedWriter;
import java.io.File;
import java.io.FileReader;
import java.io.FileWriter;
import java.io.IOException;
import java.io.PrintWriter;
import java.util.Scanner;

class Punto {
    private int x;
    private double peso;
    private boolean activo;

    public Punto(int x, double peso) {
        this.x = x;
        this.peso = peso;
    }

    public String toString() {
        return "Punto(" + x + ", " + peso + ", " + activo + ")";
    }

    public boolean equals(Object otro) {
        Punto p = (Punto) otro;
        return x == p.x;
    }
}

public class Cadenas {
    static int total = 0;

    static int siguiente() {
        return total++;
    }

    static void archivos() {
        File archivo = new File("datos_cadenas.txt");
        try {
            PrintWriter salida = new PrintWriter(new FileWriter(archivo));
            salida.println("uno 1 2.5 true");
            salida.println(42);
            salida.print("fin");
            salida.printf(" %d-%s%n", 7, "x");
            salida.close();
            BufferedWriter extra = new BufferedWriter(new FileWriter("datos_cadenas.txt", true));
            extra.write("ultima");
            extra.newLine();
            extra.close();
            BufferedReader lector = new BufferedReader(new FileReader(archivo));
            String linea;
            while ((linea = lector.readLine()) != null) {
                System.out.println("[" + linea + "]");
            }
            lector.close();
            Scanner sc = new Scanner(archivo);
            String palabra = sc.next();
            int n = sc.nextInt();
            double d = sc.nextDouble();
            boolean b = sc.nextBoolean();
            System.out.println(palabra + n + d + b + "|" + sc.nextLine() + "|");
            while (sc.hasNextLine()) {
                System.out.println(sc.nextLine().toUpperCase());
            }
            sc.close();
        } catch (IOException e) {
            System.out.println("Error de archivo");
        } finally {
            System.out.println(archivo.exists() + " " + archivo.delete() + " " + archivo.exists());
        }
    }

    public static void main(String[] args) {
        String s = "  Hola_Mundo  ";
        String t = s.trim();
        System.out.println(t.length() + " " + t.charAt(0) + " " + t.substring(5) + " " + t.substring(0, 4));
        System.out.println(t.toUpperCase() + t.toLowerCase() + t.indexOf("M") + t.indexOf("z") + t.contains("la"));
        System.out.println(t.replace("_", " ") + t.startsWith("Hola") + t.equals("x") + t.isEmpty());
        System.out.println("a\tb\\n\"c\" á " + 'x' + 1 + 2 + (1 + 2) + null + 1.0);
        System.out.println(1 + 2 + "x" + 'c' + true);
        char c = 'a';
        c++;
        int codigo = c + 1;
        char otra = (char) (codigo + 1);
        System.out.println(c + " " + codigo + " " + otra + " " + (int) otra + " " + (c - 'a'));
        String acumulado = "";
        for (int i = 0; i < 3; i++) acumulado += i;
        acumulado += 'z';
        acumulado += 1.5;
        System.out.println(acumulado);
        System.out.println(Integer.parseInt("12") + Integer.parseInt("3") + " " + Double.parseDouble("2.5"));
        System.out.println(Math.max(3, 7) + " " + Math.abs(-2.5) + " " + Math.sqrt(16) + " " + Math.pow(2, 3) + " " + Math.round(2.5));
        System.out.println(Integer.MAX_VALUE + " " + Integer.MIN_VALUE + " " + 0xFF + " " + 010 + " " + 1_000);
        System.out.printf("%d %.2f %s%n", 5, 3.14159, "ok");
        System.out.println(String.format("%05d|%-5s|", 42, "ab") + String.valueOf(9));
        Punto p = new Punto(1, 2);
        System.out.println(p);
        System.out.println("p = " + p + " " + p.equals(new Punto(1, 3)) + " " + p.toString());
        int a = siguiente();
        int b = siguiente();
        System.out.println(a + " " + b + " " + total);
        int[] v = new int[3];
        int i = 0;
        v[i++] = 5;
        v[i++] = 6;
        v[++i - 1] += 2;
        System.out.println(v[0] + v[1] + " " + v[1] + " " + i);
        int x = -7;
        x /= 2;
        int y = 17;
        y %= 5;
        long grande = 10000000000L / 3;
        System.out.println(x + " " + y + " " + grande + " " + (-7 % 3) + " " + (7 & 3) + " " + (1 << 4));
        try {
            int[] corto = new int[1];
            corto[2] = 1;
        } catch (ArrayIndexOutOfBoundsException e) {
            System.out.println("indice");
        }
        try {
            Integer.parseInt("abc");
        } catch (NumberFormatException e) {
            System.out.println("numero");
        }
        archivos();
    }
}
