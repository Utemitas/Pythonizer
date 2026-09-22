%{
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct elemento {
    char nombre[256];
    int primeraLinea;
    int contador;
    struct elemento *sig;
} ElementoTSimb;

ElementoTSimb *tSimb = NULL, *nuevo, *temp;

FILE *tiraTokens = NULL;
FILE *errores = NULL;
FILE *tablaSimbolos = NULL;

int numLinea = 1;
int numColumna = 1;
int colInicio = 1;

void escribirTiraTokens(char token[]);
void escribirError();
void insertar(ElementoTSimb **tSimb, ElementoTSimb *nuevo);
ElementoTSimb *buscar(ElementoTSimb *tSimb, char nombre[]);
void imprimir(ElementoTSimb *tSimb);
void actualizarPosicion(int longitud);

#define YY_USER_ACTION actualizarPosicion(yyleng);

%}

%option noyywrap

WS                              [ \t\r]+

COMENTARIO_LINEA                "//"[^\n]*
COMENTARIO_BLOQUE               "/*"([^*]|\*+[^*/])*\*+"/"

DIGITO                          [0-9]
HEX_DIGITO                      [0-9a-fA-F]
BIN_DIGITOS                     [0-1](_*[0-1])*

LETRA                           [a-zA-Z]
INICIO_ID                       ({LETRA}|_|\$)
RESTO_ID                        ({LETRA}|{DIGITO}|_|\$)
ID                              {INICIO_ID}{RESTO_ID}*

ENTERO_DECIMAL                  (0|[1-9](_*{DIGITO})*)
ENTERO_HEX                      (0(x|X){HEX_DIGITO}+)
ENTERO_OCT                      (0(_*[0-7])+)
ENTERO_BIN                      (0(b|B){BIN_DIGITOS})
NINT                            ({ENTERO_DECIMAL}|{ENTERO_HEX}|{ENTERO_OCT}|{ENTERO_BIN})
NLONG                           ({ENTERO_DECIMAL}|{ENTERO_HEX}|{ENTERO_OCT}|{ENTERO_BIN})(L|l)

EXPONENTE                       (e|E)(\+|-)?{DIGITO}+
EXPONENTE_HEX                   (p|P)(\+|-)?{HEX_DIGITO}+
PARTE_CON_PUNTO                 ({DIGITO}+\.{DIGITO}*)
HEX_FLOAT                       (0(X|x))(({HEX_DIGITO}\.{HEX_DIGITO}?)|{HEX_DIGITO}+){EXPONENTE_HEX}(F|f)
HEX_DOUBLE                      (0(X|x))(({HEX_DIGITO}\.{HEX_DIGITO}?)|{HEX_DIGITO}+){EXPONENTE_HEX}(D|d)?
NDOUBLE                         ({PARTE_CON_PUNTO}{EXPONENTE}?(D|d)?)|({DIGITO}+{EXPONENTE}(d|D)?)|({HEX_DOUBLE})
NFLOAT                          ({PARTE_CON_PUNTO}{EXPONENTE}?(F|f))|({DIGITO}+{EXPONENTE}(f|F)?)|({HEX_FLOAT})

CADENA                          \"([^\"\\]|\\.)*\"
CARACTER                        \'([^\'\\]|\\.)\'

%%

{WS}                { /* ignorar espacios */ }
\n                  { numLinea++; numColumna = 1; }

{COMENTARIO_LINEA}  { /* ignorar comentario de linea */ }
{COMENTARIO_BLOQUE} {
                        int i;
                        int ultimoSalto = -1;
                        for (i = 0; i < yyleng; i++) {
                            if (yytext[i] == '\n') {
                                numLinea++;
                                ultimoSalto = i;
                            }
                        }
                        if (ultimoSalto != -1) {
                            numColumna = yyleng - ultimoSalto;
                        }
                    }

    /* Palabras reservadas de Java */

"abstract"          { escribirTiraTokens("abstract"); }
"assert"            { escribirTiraTokens("assert"); }
"boolean"           { escribirTiraTokens("boolean"); }
"break"             { escribirTiraTokens("break"); }
"byte"              { escribirTiraTokens("byte"); }
"case"              { escribirTiraTokens("case"); }
"catch"             { escribirTiraTokens("catch"); }
"char"              { escribirTiraTokens("char"); }
"class"             { escribirTiraTokens("class"); }
"const"             { escribirTiraTokens("const"); }
"continue"          { escribirTiraTokens("continue"); }
"default"           { escribirTiraTokens("default"); }
"do"                { escribirTiraTokens("do"); }
"double"            { escribirTiraTokens("double"); }
"else"              { escribirTiraTokens("else"); }
"enum"              { escribirTiraTokens("enum"); }
"extends"           { escribirTiraTokens("extends"); }
"final"             { escribirTiraTokens("final"); }
"finally"           { escribirTiraTokens("finally"); }
"float"             { escribirTiraTokens("float"); }
"for"               { escribirTiraTokens("for"); }
"goto"              { escribirTiraTokens("goto"); }
"if"                { escribirTiraTokens("if"); }
"implements"        { escribirTiraTokens("implements"); }
"import"            { escribirTiraTokens("import"); }
"instanceof"        { escribirTiraTokens("instanceof"); }
"int"               { escribirTiraTokens("int"); }
"interface"         { escribirTiraTokens("interface"); }
"long"              { escribirTiraTokens("long"); }
"native"            { escribirTiraTokens("native"); }
"new"               { escribirTiraTokens("new"); }
"package"           { escribirTiraTokens("package"); }
"private"           { escribirTiraTokens("private"); }
"protected"         { escribirTiraTokens("protected"); }
"public"            { escribirTiraTokens("public"); }
"return"            { escribirTiraTokens("return"); }
"short"             { escribirTiraTokens("short"); }
"static"            { escribirTiraTokens("static"); }
"strictfp"          { escribirTiraTokens("strictfp"); }
"super"             { escribirTiraTokens("super"); }
"switch"            { escribirTiraTokens("switch"); }
"synchronized"      { escribirTiraTokens("synchronized"); }
"this"              { escribirTiraTokens("this"); }
"throw"             { escribirTiraTokens("throw"); }
"throws"            { escribirTiraTokens("throws"); }
"transient"         { escribirTiraTokens("transient"); }
"try"               { escribirTiraTokens("try"); }
"void"              { escribirTiraTokens("void"); }
"volatile"          { escribirTiraTokens("volatile"); }
"while"             { escribirTiraTokens("while"); }

    /* literales reservados */
"true"              { escribirTiraTokens("true"); }
"false"             { escribirTiraTokens("false"); }
"null"              { escribirTiraTokens("null"); }
"var"               { escribirTiraTokens("var"); }
"yield"             { escribirTiraTokens("yield"); }
"record"            { escribirTiraTokens("record"); }
"sealed"            { escribirTiraTokens("sealed"); }
"permits"           { escribirTiraTokens("permits"); }
"non-sealed"        { escribirTiraTokens("non-sealed"); }
"module"            { escribirTiraTokens("module"); }
"requires"          { escribirTiraTokens("requires"); }
"exports"           { escribirTiraTokens("exports"); }
"opens"             { escribirTiraTokens("opens"); }
"provides"          { escribirTiraTokens("provides"); }
"uses"              { escribirTiraTokens("uses"); }
"with"              { escribirTiraTokens("with"); }
"to"                { escribirTiraTokens("to"); }
"transitive"        { escribirTiraTokens("transitive"); }
"open"              { escribirTiraTokens("open"); }


{ID}                {
                        char tokenId[300];
                        snprintf(tokenId, sizeof(tokenId), "id.\"%s\"", yytext);
                        escribirTiraTokens(tokenId);

                        temp = buscar(tSimb, yytext);
                        if (temp == NULL) {
                            nuevo = (ElementoTSimb *) malloc(sizeof(ElementoTSimb));
                            if (nuevo != NULL) {
                                strcpy(nuevo->nombre, yytext);
                                nuevo->primeraLinea = numLinea;
                                nuevo->contador = 1;
                                insertar(&tSimb, nuevo);
                            }
                        } else {
                            temp->contador++;
                        }
                    }
{NINT}              {
                        char tokenNum[300];
                        snprintf(tokenNum, sizeof(tokenNum), "nint.%s", yytext);
                        escribirTiraTokens(tokenNum);
                    }
{NLONG}             {
                        char tokenNum[300];
                        snprintf(tokenNum, sizeof(tokenNum), "nlong.%s", yytext);
                        escribirTiraTokens(tokenNum);
                    }
{NDOUBLE}           {
                        char tokenNum[300];
                        snprintf(tokenNum, sizeof(tokenNum), "ndouble.%s", yytext);
                        escribirTiraTokens(tokenNum);
                    }
{NFLOAT}            {
                        char tokenNum[300];
                        snprintf(tokenNum, sizeof(tokenNum), "nfloat.%s", yytext);
                        escribirTiraTokens(tokenNum);
                    }

{CADENA}            {
                        char tokenStr[300];
                        snprintf(tokenStr, sizeof(tokenStr), "cadena", yytext);
                        escribirTiraTokens(tokenStr);
                    }
{CARACTER}          {
                        char tokenChar[300];
                        snprintf(tokenChar, sizeof(tokenChar), "caracter", yytext);
                        escribirTiraTokens(tokenChar);
                    }

    /*  Aritmeticos */
"++"                { escribirTiraTokens("++"); }
"--"                { escribirTiraTokens("--"); }
"+"                 { escribirTiraTokens("+"); }
"-"                 { escribirTiraTokens("-"); }
"*"                 { escribirTiraTokens("*"); }
"/"                 { escribirTiraTokens("/"); }
"%"                 { escribirTiraTokens("%"); }

    /* Relacionales */
"=="                { escribirTiraTokens("=="); }
"!="                { escribirTiraTokens("!="); }
"<="                { escribirTiraTokens("<="); }
">="                { escribirTiraTokens(">="); }
"<"                 { escribirTiraTokens("<"); }
">"                 { escribirTiraTokens(">"); }

    /*  Logicos */
"&&"                { escribirTiraTokens("&&"); }
"||"                { escribirTiraTokens("||"); }
"!"                 { escribirTiraTokens("!"); }

    /* Nivel de bits */
"<<="               { escribirTiraTokens("<<="); }
">>="               { escribirTiraTokens(">>="); }
">>>"               { escribirTiraTokens(">>>"); }
"<<"                { escribirTiraTokens("<<"); }
">>"                { escribirTiraTokens(">>"); }
"&"                 { escribirTiraTokens("&"); }
"|"                 { escribirTiraTokens("|"); }
"^"                 { escribirTiraTokens("^"); }
"~"                 { escribirTiraTokens("~"); }

    /*  Asignacion  */
"+="                { escribirTiraTokens("+="); }
"-="                { escribirTiraTokens("-="); }
"*="                { escribirTiraTokens("*="); }
"/="                { escribirTiraTokens("/="); }
"%="                { escribirTiraTokens("%="); }
"&="                { escribirTiraTokens("&="); }
"|="                { escribirTiraTokens("|="); }
"^="                { escribirTiraTokens("^="); }
"="                 { escribirTiraTokens("="); }

    /* Otros */
"->"                { escribirTiraTokens("->"); }
"::"                { escribirTiraTokens("::"); }
"..."               { escribirTiraTokens("..."); }
"?"                 { escribirTiraTokens("?"); }
":"                 { escribirTiraTokens(":"); }
"."                 { escribirTiraTokens("."); }

    /*  Delimitadores */
"("                 { escribirTiraTokens("("); }
")"                 { escribirTiraTokens(")"); }
"{"                 { escribirTiraTokens("{"); }
"}"                 { escribirTiraTokens("}"); }
"["                 { escribirTiraTokens("["); }
"]"                 { escribirTiraTokens("]"); }
";"                 { escribirTiraTokens(";"); }
","                 { escribirTiraTokens(","); }
"@"                 { escribirTiraTokens("@"); }

    /*  Cualquier caracter no reconocido -> error lexico */
.                   { escribirError(); }

%%

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "Uso: %s <archivo.java>\n", argv[0]);
        return 1;
    }

    yyin = fopen(argv[1], "r");
    tiraTokens = fopen("tokens.txt", "w");
    errores = fopen("errores.txt", "w");
    tablaSimbolos = fopen("tabla_simbolos.txt", "w");
    tSimb = NULL;

    if (yyin != NULL && tiraTokens != NULL && errores != NULL && tablaSimbolos != NULL) {
        fprintf(tiraTokens, "%-10s%-10s%-30s%-30s\n", "No linea", "Columna", "lexema", "token");
        fprintf(errores, "%-10s%-10s%-30s\n", "No linea", "Columna", "Descripcion");
        yylex(); 

        imprimir(tSimb);
    } else {
        fprintf(stderr, "No se pudo abrir el archivo de entrada o crear los archivos de salida\n");
    }

    if (yyin != NULL) fclose(yyin);
    if (tiraTokens != NULL) fclose(tiraTokens);
    if (errores != NULL) fclose(errores);
    if (tablaSimbolos != NULL) fclose(tablaSimbolos);

    return 0;
}

void escribirTiraTokens(char token[]) {
    fprintf(tiraTokens, "%-10d%-10d%-30s%-30s\n", numLinea, colInicio, yytext, token);
}

void escribirError() {
    char msg[300];
    snprintf(msg, sizeof(msg), "Error lexico, simbolo '%s' no definido", yytext);
    fprintf(errores, "%-10d%-10d%-40s\n", numLinea, colInicio, msg);
}

void insertar(ElementoTSimb **tSimb, ElementoTSimb *nuevo) {
    static ElementoTSimb *cola = NULL;
    nuevo->sig = NULL;
    if (*tSimb == NULL) {
        *tSimb = nuevo;
    } else {
        cola->sig = nuevo;
    }
    cola = nuevo;
}

ElementoTSimb * buscar(ElementoTSimb *tSimb, char nombre[]) {
    while (tSimb != NULL && strcmp(nombre, tSimb->nombre) != 0)
        tSimb = tSimb->sig;
    return tSimb;
}

void imprimir(ElementoTSimb *tSimb) {
    fprintf(tablaSimbolos, "Tabla de simbolos\n");
    fprintf(tablaSimbolos, "%-20s%-15s%-10s\n", "Lexema", "PrimeraLinea", "Cantidad");
    while (tSimb != NULL) {
        fprintf(tablaSimbolos, "%-20s%-15d%-10d\n", tSimb->nombre, tSimb->primeraLinea, tSimb->contador);
        tSimb = tSimb->sig;
    }
}

void actualizarPosicion(int longitud) {
    colInicio = numColumna;
    numColumna += longitud;
}
