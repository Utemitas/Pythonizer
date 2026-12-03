package modelo;

public class Revista extends Material {
    private int numero;

    public Revista(String titulo, int anio, int numero) {
        super(titulo, anio);
        this.numero = numero;
    }

    @Override
    public String ficha() {
        return "Revista: " + super.ficha() + ", num. " + numero;
    }
}
