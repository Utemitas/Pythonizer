public class CuentaBancaria {
    private String titular;
    private int saldo;

    public CuentaBancaria(String titular, int inicial) {
        this.titular = titular;
        this.saldo = inicial;
    }

    public void depositar(int monto) {
        if (monto <= 0) {
            throw new IllegalArgumentException("El monto debe ser positivo");
        }
        saldo += monto;
    }

    public boolean retirar(int monto) {
        if (monto > saldo) {
            return false;
        }
        saldo -= monto;
        return true;
    }

    public String resumen() {
        return titular + ": $" + saldo;
    }

    public static void main(String[] args) {
        CuentaBancaria cuenta = new CuentaBancaria("Ana", 500);
        cuenta.depositar(250);
        System.out.println(cuenta.resumen());
        System.out.println("Retiro de 1000: " + cuenta.retirar(1000));
        System.out.println("Retiro de 300: " + cuenta.retirar(300));
        try {
            cuenta.depositar(-5);
        } catch (IllegalArgumentException e) {
            System.out.println("Error: " + e.getMessage());
        } finally {
            System.out.println(cuenta.resumen());
        }
    }
}
