package modelo;

import java.io.Serializable;

public class Persona implements Serializable {
    private static final long serialVersionUID = 1L;
    private static int total = 0;
    protected String nombre;
    protected int edad;
    private int[] visitas = new int[3];

    public Persona(String nombre, int edad) {
        this.nombre = nombre;
        this.edad = edad;
        total++;
    }

    public static int getTotal() {
        return total;
    }

    public String getNombre() {
        return nombre;
    }

    public void cumplirAnios() {
        edad++;
        visitas[0]++;
    }

    public String presentar() {
        return Formato.resaltar(getNombre()) + " (" + edad + ")";
    }

    public String aLinea() {
        return nombre + "," + edad;
    }
}
