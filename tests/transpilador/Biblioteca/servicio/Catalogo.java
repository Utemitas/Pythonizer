package servicio;

import modelo.Material;
import modelo.Socio;

public class Catalogo {
    private Material[] materiales;
    private int cantidad = 0;

    public Catalogo(int capacidad) {
        materiales = new Material[capacidad];
    }

    public void agregar(Material material) {
        if (cantidad < materiales.length) {
            materiales[cantidad] = material;
            cantidad++;
        }
    }

    public int getCantidad() {
        return cantidad;
    }

    public Material obtener(int posicion) {
        return materiales[posicion];
    }

    public void listar() {
        for (int i = 0; i < cantidad; i++) {
            System.out.println(materiales[i].ficha());
        }
    }

    public String prestar(String titulo, Socio socio) {
        for (int i = 0; i < cantidad; i++) {
            Material actual = materiales[i];
            if (actual.getTitulo().equals(titulo)) {
                if (actual.estaPrestado()) {
                    return titulo + " ya esta prestado";
                }
                actual.marcarPrestado();
                socio.sumarPrestamo();
                return titulo + " prestado al socio " + socio.getFolio();
            }
        }
        return titulo + " no esta en el catalogo";
    }

    public int contarDisponibles() {
        int libres = 0;
        for (int i = 0; i < cantidad; i++) {
            if (!materiales[i].estaPrestado()) {
                libres++;
            }
        }
        return libres;
    }
}
