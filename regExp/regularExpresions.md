Lista con las expresiones regulares obtenidas(Tener en cuenta que id puede ser palabra reservada, pero eso se verifica después):
    letra = [A-Z a-z]
    digito = [0-9]
    simbolo = !,·$%&/()=?¿*Ç¨´;:_ç-.¡[]{}¬½~#@|º⅛£⅜⅝⅞™±°˛¯ˇ˘÷˙×...

    id = (_|$|letra)(letra|digito|_|$)*
    { = {
    } = }
    ( = (
    ) = )
    = = =
    ; = ;
    nint = digito+
    ndouble = digito+.digito+
    nfloat = digito+.digito+f
    str = "(letra|digito|simbolo|\(letra|"|\))*"|'(letra|digito|simbolo|\(letra|'|\))*'
    , = ,
    [ = [
    ] = ]
    < = <
    > = >
    + = +
    && = &&
    / = /
    == = ==
    % = %