public class test10 {
    public static void main(String[] args) {
        int i, j;
        int suma = 0;
        for (i = 1; i <= 3; i++) {
            for (j = 1; j <= 3; j++) {
                suma = suma + i * j;
                System.out.println("i=" + i + " j=" + j);
            }
        }
        System.out.println("Suma total: " + suma);
    }
}
