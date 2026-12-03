package modelo;

public class Alumno extends Persona {
    private String carrera;

    public Alumno(String nombre, int edad, String carrera) {
        super(nombre, edad);
        this.carrera = carrera;
    }

    @Override
    public String presentar() {
        return super.presentar() + " estudia " + carrera;
    }
}
