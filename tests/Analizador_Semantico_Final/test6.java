public class test6 {

    static double metodo1() {
        double a = 3.16;
        double b = 5.77;
        double c = a * b;
        return c;
    }

    static double metodo2() {
        double a = 12.5;
        double b = 4.2;
        double c = a / b;
        return c;
    }

    static double metodo3() {
        double a = 9.81;
        double b = 2.0;
        double c = a - b;
        return c;
    }

    public static void main(String[] args) {
        System.out.println("Metodo 1: " + test6.metodo1());
        System.out.println("Metodo 2: " + test6.metodo2());
        System.out.println("Metodo 3: " + test6.metodo3());
    }
}   