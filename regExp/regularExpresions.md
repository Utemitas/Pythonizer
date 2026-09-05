Lista con las expresiones regulares obtenidas(Tener en cuenta que id puede ser palabra reservada, pero eso se verifica después):
    letra = [A-Z a-z]
    digito = [0-9]
    id = letra(letra|digito)*

    { = "{"
    } = "}"
    ( = "("
    ) = ")"
    = = "="
    ; = ";"
    nint = digito +
    nfloat = digito+ . digito+
    str = '"' ([^"\] | '\' .)* '"'
    , = ","
    [ = "["
    ] = "]"
    < = "<"
    > = ">"
    + = "+"
    && = "&&"
    / = "/"
    == = "=="
    % = "%"