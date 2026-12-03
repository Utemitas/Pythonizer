package datos;

import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.ObjectInputStream;
import java.io.ObjectOutputStream;
import modelo.Producto;

public class Inventario {
    private String ruta;

    public Inventario(String ruta) {
        this.ruta = ruta;
    }

    public void guardar(Producto producto) {
        try (ObjectOutputStream salida = new ObjectOutputStream(new FileOutputStream(ruta))) {
            salida.writeObject(producto);
        } catch (IOException e) {
            System.out.println("Error: " + e.getMessage());
        }
    }

    public Producto cargar() {
        try (ObjectInputStream entrada = new ObjectInputStream(new FileInputStream(ruta))) {
            return (Producto) entrada.readObject();
        } catch (IOException | ClassNotFoundException e) {
            System.out.println("Error: " + e.getMessage());
        }
        return null;
    }
}
