package modelo;

public class Socio {
    private static int siguiente = 1;
    private int folio;
    private String nombre;
    private int prestamos = 0;

    public Socio(String nombre) {
        this.nombre = nombre;
        this.folio = siguiente;
        siguiente++;
    }

    public String getNombre() {
        return nombre;
    }

    public int getFolio() {
        return folio;
    }

    public int getPrestamos() {
        return prestamos;
    }

    public void sumarPrestamo() {
        prestamos++;
    }
}
