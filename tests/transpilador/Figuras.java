public class Figuras {

    public static void main(String[] args) {
        Figura[] figuras = new Figura[3];
        figuras[0] = new Rectangulo(4, 5);
        figuras[1] = new Cuadrado(3);
        figuras[2] = new Triangulo(6, 4);

        int total = 0;
        for (Figura figura : figuras) {
            System.out.println(figura.describir());
            total += figura.area();
        }
        System.out.println("Area total: " + total);
    }
}

class Figura {
    protected String nombre;

    public Figura(String nombre) {
        this.nombre = nombre;
    }

    public int area() {
        return 0;
    }

    public String describir() {
        return nombre + " de area " + area();
    }
}

class Rectangulo extends Figura {
    protected int base;
    protected int altura;

    public Rectangulo(int base, int altura) {
        super("Rectangulo");
        this.base = base;
        this.altura = altura;
    }

    @Override
    public int area() {
        return base * altura;
    }
}

class Cuadrado extends Rectangulo {
    public Cuadrado(int lado) {
        super(lado, lado);
        nombre = "Cuadrado";
    }
}

class Triangulo extends Figura {
    private int base;
    private int altura;

    public Triangulo(int base, int altura) {
        super("Triangulo");
        this.base = base;
        this.altura = altura;
    }

    @Override
    public int area() {
        return base * altura / 2;
    }
}
