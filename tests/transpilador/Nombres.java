import java.util.Scanner;

public class Nombres {
    private int from = 3;
    private int len;

    static int lambda(int in, int str) {
        return in * str;
    }

    int leer(Scanner entrada) {
        return entrada.nextInt() + from;
    }

    public static void main(String[] args) {
        Scanner input = new Scanner(System.in);
        int max = Math.max(3, 8);
        int min = Math.min(max, 5);
        int sum = 0;
        String str = "texto";
        int[] list = {max, min, str.length()};
        for (int range = 0; range < list.length; range++) {
            sum += list[range];
        }
        System.out.println(str + " " + sum + " " + lambda(max, min));
        Nombres objeto = new Nombres();
        objeto.len = 2;
        objeto.from += objeto.len;
        System.out.println(objeto.from + " " + (-16 >>> 28) + " " + (-16L >>> 60));
        int n = input.nextInt();
        input.nextLine();
        String linea = input.nextLine();
        System.out.println(n + ":" + linea + ":" + objeto.leer(input));
        for (int i = 0; i < 2; i++) {
            int repetida = i;
            System.out.print(repetida);
        }
        for (int i = 0; i < 2; i++) {
            String repetida = "r" + i;
            System.out.print(repetida);
        }
        System.out.println();
    }
}
