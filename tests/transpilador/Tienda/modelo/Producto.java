package modelo;

import java.io.Serializable;

public class Producto implements Serializable {
    private static final long serialVersionUID = 1L;
    protected String nombre;
    protected int precio;
    protected int existencias;

    public Producto(String nombre, int precio, int existencias) {
        this.nombre = nombre;
        this.precio = precio;
        this.existencias = existencias;
    }

    public String getNombre() {
        return nombre;
    }

    public int getPrecio() {
        return precio;
    }

    public int getExistencias() {
        return existencias;
    }

    public void descontar(int cantidad) {
        existencias -= cantidad;
    }

    public String etiqueta() {
        return nombre + " $" + precio + " x" + existencias;
    }
}
