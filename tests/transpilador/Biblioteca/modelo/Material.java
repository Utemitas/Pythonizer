package modelo;

public class Material {
    protected String titulo;
    protected int anio;
    private boolean prestado = false;

    public Material(String titulo, int anio) {
        this.titulo = titulo;
        this.anio = anio;
    }

    public String getTitulo() {
        return titulo;
    }

    public boolean estaPrestado() {
        return prestado;
    }

    public void marcarPrestado() {
        prestado = true;
    }

    public String ficha() {
        return titulo + " (" + anio + ")";
    }
}
