package ventas;

public class SinExistencias extends Exception {
    public SinExistencias(String mensaje) {
        super(mensaje);
    }
}
