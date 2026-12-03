package persistencia;

import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.ObjectInputStream;
import java.io.ObjectOutputStream;

public class ArchivoObjetos {
    private String ruta;

    public ArchivoObjetos(String ruta) {
        this.ruta = ruta;
    }

    public void guardar(Object objeto) {
        try (ObjectOutputStream salida = new ObjectOutputStream(new FileOutputStream(ruta))) {
            salida.writeObject(objeto);
        } catch (IOException e) {
            System.out.println("Error: " + e.getMessage());
        }
    }

    public Object cargar() {
        try (ObjectInputStream entrada = new ObjectInputStream(new FileInputStream(ruta))) {
            return entrada.readObject();
        } catch (IOException | ClassNotFoundException e) {
            System.out.println("Error: " + e.getMessage());
        }
        return null;
    }
}
