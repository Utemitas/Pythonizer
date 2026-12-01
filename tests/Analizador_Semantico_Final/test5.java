public class test5 {
    static int sumar(int a, int b) {
        return a + b;
    }

    static boolean esPar(int n) {
        return n % 2 == 0;
    }

    public static void main(String[] args) {
        int total = test5.sumar(5, 3);
        System.out.println("Suma: " + total);
        System.out.println("¿Es par? " + test5.esPar(total));
    }
}   