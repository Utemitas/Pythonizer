Lista con las expresiones regulares obtenidas(Tener en cuenta que id puede ser palabra reservada, pero eso se verifica después):
    letra      = [A-Za-z]
    digito     = [0-9]
    hexdigito  = [0-9A-Fa-f]

    ws                = (' '|'\t'|'\n'|'\r')+
    comentario_linea  = //(cualquier caracter excepto '\n')*
    comentario_bloque = /\*(cualquier secuencia que no contenga '*/')*\*/

    id = (_|$|letra)(letra|digito|_|$)*

    entero_decimal = (0|[1-9]digito*)
    entero_hex     = 0(x|X)hexdigito+
    entero_octal   = 0[0-7]+
    entero_binario = 0(b|B)[0-1]+
    nint = (entero_decimal|entero_hex|entero_octal|entero_binario)(l|L)?

    exponente = (e|E)(+|-)?digito+
    ndouble = digito+.digito+exponente?(d|D)?digito+exponente(d|D)?
    nfloat  = digito+.digito+exponente?(f|F)digito+exponente(f|F)

    escape       = \(n|t|r|b|f|0|'|"|\)
    car_normal   = cualquier caracter excepto ' o \ o salto de línea
    car = '(car_normal|escape)'
    str = "(car_normal|escape)*"

    Aritméticos:   +   -   *   /   %   ++   --
    Relacionales:  ==  !=  <   >   <=  >=
    Lógicos:       &&  ||  !
    A nivel de bit: &   |   ^   ~   <<  >>  >>>
    Asignación:    =   +=  -=  *=  /=  %=  &=  |=  ^=  <<=  >>=  >>>=
    Otros:         ?   :   .   ->  ::  ...

    Delimitadores y de puntuación: (   )   {   }   [   ]   ;   ,   @
Notas que dió Claudio:
    ws, comentario_linea y comentario_bloque no generan token pero si es necesario reconocerlas para saltarselas

    Cosas que Java permite pero que dejo fuera a propósito por complejidad:
        Números con punto sin dígitos a un lado (5. o .5)
        Separadores de dígitos con guion bajo (1_000_000)
        Literales flotantes en hexadecimal (0x1.8p3)

    Importante para la implementación: tu lexer debe usar la regla de "maximal munch" (coincidencia más larga posible). Por ejemplo, al ver >>>= tiene que intentar reconocer primero >>>=, luego >>>, luego >>, luego >=, y solo al final >. Si comparas en el orden equivocado vas a partir mal tokens como >>= o <<=.