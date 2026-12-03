package modelo;

public class Libro extends Material {
    private String autor;

    public Libro(String titulo, int anio, String autor) {
        super(titulo, anio);
        this.autor = autor;
    }

    @Override
    public String ficha() {
        return "Libro: " + super.ficha() + ", de " + autor;
    }
}
