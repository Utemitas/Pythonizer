package modelo;

public class ProductoPerecedero extends Producto {
    private static final long serialVersionUID = 1L;
    private int dias;

    public ProductoPerecedero(String nombre, int precio, int existencias, int dias) {
        super(nombre, precio, existencias);
        this.dias = dias;
    }

    @Override
    public int getPrecio() {
        if (dias <= 3) {
            return precio / 2;
        }
        return precio;
    }

    @Override
    public String etiqueta() {
        return super.etiqueta() + " (caduca en " + dias + " dias)";
    }
}
