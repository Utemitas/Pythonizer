Lista con las expresiones regulares obtenidas(Tener en cuenta que id puede ser palabra reservada, pero eso se verifica después):
    letra      = [A-Za-z]
    digito     = [0-9]
    hexdigito  = [0-9A-Fa-f]

    ws                = (' '|'\t'|'\n'|'\r')+
    comentario_linea  = //(cualquier caracter excepto '\n')*
    comentario_bloque = /\*(cualquier secuencia que no contenga '*/')*\*/

    letra_unicode  = cualquier carácter donde Character.isLetter(c) sea verdadero (incluye á, é, ñ, ü, letras griegas, cirílicas, chinas, etc.)
    digito_unicode = cualquier carácter donde Character.isDigit(c) sea verdadero (superset de digito = [0-9], incluye dígitos de otros sistemas de escritura)
    inicio_id  = (letra_unicode|_|$)
    resto_id   = (letra_unicode|digito_unicode|_|$)
    id = inicio_id resto_id*

    entero_decimal = (0|[1-9](_*digito)*)
    entero_hex     = 0(x|X)hexdigitos
    entero_octal   = 0(_*[0-7])+
    entero_binario = 0(b|B)digitos_binarios      donde digitos_binarios = [0-1](_*[0-1])*
    nint = (entero_decimal|entero_hex|entero_octal|entero_binario)(l|L)?

    exponente = (e|E)(+|-)?digitos
    parte_con_punto = digitos.digitos?      // cubre "5.3" y "5."
                    | .digitos             // cubre ".5"
    ndouble = parte_con_punto exponente?(d|D)? | digitos exponente(d|D)? | digitos(d|D)
    nfloat  = parte_con_punto exponente?(f|F) | digitos exponente(f|F)N| digitos(f|F)

    exponente_hex = (p|P)(+|-)?digitos
    nhexfloat = 0(x|X)(hexdigitos.hexdigitos?|hexdigitos) exponente_hex (f|F|d|D)?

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

    Importante para la implementación: tu lexer debe usar la regla de "maximal munch" (coincidencia más larga posible). Por ejemplo, al ver >>>= tiene que intentar reconocer primero >>>=, luego >>>, luego >>, luego >=, y solo al final >. Si comparas en el orden equivocado vas a partir mal tokens como >>= o <<=.