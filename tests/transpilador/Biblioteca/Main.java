import java.io.File;
import modelo.*;
import persistencia.Respaldo;
import servicio.Catalogo;

public class Main {

    public static void main(String[] args) {
        Catalogo catalogo = new Catalogo(10);
        catalogo.agregar(new Libro("El Quijote", 1605, "Cervantes"));
        catalogo.agregar(new Libro("Pedro Paramo", 1955, "Rulfo"));
        catalogo.agregar(new Revista("Ciencia Hoy", 2024, 12));
        catalogo.listar();

        Socio socio = new Socio("Marta");
        System.out.println(catalogo.prestar("Pedro Paramo", socio));
        System.out.println(catalogo.prestar("Pedro Paramo", socio));
        System.out.println(catalogo.prestar("Rayuela", socio));
        System.out.println("Prestamos de " + socio.getNombre() + ": " + socio.getPrestamos());
        System.out.println("Disponibles: " + catalogo.contarDisponibles());

        Respaldo respaldo = new Respaldo("catalogo.txt");
        respaldo.guardar(catalogo);
        respaldo.mostrar();
        new File("catalogo.txt").delete();
    }
}
