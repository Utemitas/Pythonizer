import java.util.Scanner;
import java.io.File;
import modelo.*;
import persistencia.ArchivoTexto;
import persistencia.ArchivoObjetos;

public class Main {

    public static void main(String[] args) {
        Persona ana = new Persona("Ana", 20);
        Alumno luis = new Alumno("Luis", 22, "ISC");
        luis.cumplirAnios();
        System.out.println(ana.presentar());
        System.out.println(luis.presentar());
        System.out.println("Personas creadas: " + Persona.getTotal());

        ArchivoTexto texto = new ArchivoTexto("personas.txt");
        texto.guardar(ana);
        texto.guardar(luis);
        System.out.println("Lineas guardadas: " + texto.contarLineas());
        texto.mostrar();

        ArchivoObjetos objetos = new ArchivoObjetos("persona.dat");
        objetos.guardar(luis);
        Alumno copia = (Alumno) objetos.cargar();
        System.out.println("Recuperado: " + copia.presentar());

        Persona[] grupo = new Persona[2];
        grupo[0] = ana;
        grupo[1] = copia;
        for (Persona p : grupo) {
            System.out.println(p.getNombre());
        }
        new File("personas.txt").delete();
        new File("persona.dat").delete();
    }
}
