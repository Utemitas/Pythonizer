%{
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef ANALIZADOR_SEMANTICO
#include "parser_semantico.tab.h"
#define ASIGNAR_VALOR_TOKEN(valor) (yylval.str = strdup(valor))
#else
#include "parser.tab.h"
#define ASIGNAR_VALOR_TOKEN(valor) ((void)0)
#endif

/* Algunas versiones antiguas de Bison no la declaran en el .tab.h */
extern YYLTYPE yylloc;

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
int totalErroresLexicos = 0;
#ifdef ANALIZADOR_SEMANTICO
#define MAX_TIPOS 512
static char nombresTipos[MAX_TIPOS][256];
static int cantidadTipos = 0;
static int esperaNombreClase = 0;

static int esTipoSemantico(const char *nombre) {
    int i;
    static const char *tiposJava[] = {
        "String", "Scanner", "Object", "Exception", "RuntimeException",
        "ArithmeticException", "NullPointerException", "NumberFormatException",
        "IllegalArgumentException", "IllegalStateException",
        "ArrayIndexOutOfBoundsException", "IndexOutOfBoundsException",
        "StringIndexOutOfBoundsException", "ClassCastException",
        "UnsupportedOperationException",
        "IOException", "FileNotFoundException", "EOFException", "ClassNotFoundException",
        "Integer", "Long", "Float", "Double", "Boolean",
        "File", "FileReader", "FileWriter", "BufferedReader", "BufferedWriter",
        "PrintWriter", "FileInputStream", "FileOutputStream",
        "ObjectInputStream", "ObjectOutputStream", "LectorArchivo", NULL
    };
    for (i = 0; tiposJava[i] != NULL; ++i)
        if (strcmp(nombre, tiposJava[i]) == 0) return 1;
    for (i = 0; i < cantidadTipos; ++i)
        if (strcmp(nombre, nombresTipos[i]) == 0) return 1;
    return 0;
}

static void registrarTipoSemantico(const char *nombre) {
    if (cantidadTipos < MAX_TIPOS) {
        snprintf(nombresTipos[cantidadTipos], sizeof(nombresTipos[cantidadTipos]),
                 "%s", nombre);
        cantidadTipos++;
    }
}

/* Clases declaradas en otros archivos del proyecto: una por línea en tipos.txt
   (lo escribe la aplicación en la carpeta temporal del análisis). */
static void cargarTiposExternos(void) {
    char nombre[256];
    FILE *archivo = fopen("tipos.txt", "r");
    if (archivo == NULL) return;
    while (fscanf(archivo, "%255s", nombre) == 1) registrarTipoSemantico(nombre);
    fclose(archivo);
}
#endif

void escribirTiraTokens(char token[]);
void escribirError();
void insertar(ElementoTSimb **tSimb, ElementoTSimb *nuevo);
ElementoTSimb *buscar(ElementoTSimb *tSimb, char nombre[]);
void imprimir(ElementoTSimb *tSimb);
void actualizarPosicion(int longitud);
static int contarCaracteres(const char *texto, int longitud);
int iniciarLexer(const char *archivo);
void finalizarLexer(void);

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
/* Java permite letras de cualquier idioma. Flex lee bytes, asi que se describen
   en UTF-8; se dejan fuera simbolos como el signo de interrogacion invertido. */
LETRA_UNICODE                   (\xC3[\x80-\x96\x98-\xB6\xB8-\xBF]|[\xC4-\xDF][\x80-\xBF]|[\xE0\xE1\xE4-\xED][\x80-\xBF]{2}|\xE3[\x81-\xBF][\x80-\xBF]|\xF0[\x90-\x9E\xA0-\xBF][\x80-\xBF]{2})
CARACTER_UTF8                   ([\xC2-\xDF][\x80-\xBF]|[\xE0-\xEF][\x80-\xBF]{2}|[\xF0-\xF4][\x80-\xBF]{3})
INICIO_ID                       ({LETRA}|{LETRA_UNICODE}|_|\$)
RESTO_ID                        ({LETRA}|{LETRA_UNICODE}|{DIGITO}|_|\$)
ID                              {INICIO_ID}{RESTO_ID}*

ENTERO_DECIMAL                  (0|[1-9](_*{DIGITO})*)
ENTERO_HEX                      (0(x|X){HEX_DIGITO}(_*{HEX_DIGITO})*)
ENTERO_OCT                      (0(_*[0-7])+)
ENTERO_BIN                      (0(b|B){BIN_DIGITOS})
NINT                            ({ENTERO_DECIMAL}|{ENTERO_HEX}|{ENTERO_OCT}|{ENTERO_BIN})
NLONG                           ({ENTERO_DECIMAL}|{ENTERO_HEX}|{ENTERO_OCT}|{ENTERO_BIN})(L|l)

EXPONENTE                       (e|E)(\+|-)?{DIGITO}+
EXPONENTE_HEX                   (p|P)(\+|-)?{HEX_DIGITO}+
PARTE_CON_PUNTO                 (({DIGITO}+\.{DIGITO}*)|(\.{DIGITO}+))
HEX_FLOAT                       (0(X|x))(({HEX_DIGITO}\.{HEX_DIGITO}?)|{HEX_DIGITO}+){EXPONENTE_HEX}(F|f)
HEX_DOUBLE                      (0(X|x))(({HEX_DIGITO}\.{HEX_DIGITO}?)|{HEX_DIGITO}+){EXPONENTE_HEX}(D|d)?
NDOUBLE                         ({PARTE_CON_PUNTO}{EXPONENTE}?(D|d)?)|({DIGITO}+{EXPONENTE}(d|D)?)|({HEX_DOUBLE})|({DIGITO}+(d|D))
NFLOAT                          ({PARTE_CON_PUNTO}{EXPONENTE}?(F|f))|({DIGITO}+{EXPONENTE}(f|F)?)|({HEX_FLOAT})|({DIGITO}+(f|F))

CADENA                          \"([^\"\\\n]|\\.)*\"
CARACTER                        \'([^\'\\\n]|{CARACTER_UTF8}|\\u+{HEX_DIGITO}{4}|\\[0-7]{1,3}|\\.)\'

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
                            numColumna = contarCaracteres(yytext + ultimoSalto + 1, yyleng - ultimoSalto - 1) + 1;
                        }
                    }

    /* Palabras reservadas de Java */

"abstract"          { escribirTiraTokens("abstract"); return PR_ABSTRACT; }
"assert"            { escribirTiraTokens("assert"); return PR_ASSERT; }
"boolean"           { escribirTiraTokens("boolean"); return PR_BOOLEAN; }
"break"             { escribirTiraTokens("break"); return PR_BREAK; }
"byte"              { escribirTiraTokens("byte"); return PR_BYTE; }
"case"              { escribirTiraTokens("case"); return PR_CASE; }
"catch"             { escribirTiraTokens("catch"); return PR_CATCH; }
"char"              { escribirTiraTokens("char"); return PR_CHAR; }
"class"             {
                        escribirTiraTokens("class");
#ifdef ANALIZADOR_SEMANTICO
                        esperaNombreClase = 1;
#endif
                        return PR_CLASS;
                    }
"const"             { escribirTiraTokens("const"); return PR_CONST; }
"continue"          { escribirTiraTokens("continue"); return PR_CONTINUE; }
"default"           { escribirTiraTokens("default"); return PR_DEFAULT; }
"do"                { escribirTiraTokens("do"); return PR_DO; }
"double"            { escribirTiraTokens("double"); return PR_DOUBLE; }
"else"              { escribirTiraTokens("else"); return PR_ELSE; }
"enum"              { escribirTiraTokens("enum"); return PR_ENUM; }
"extends"           { escribirTiraTokens("extends"); return PR_EXTENDS; }
"final"             { escribirTiraTokens("final"); return PR_FINAL; }
"finally"           { escribirTiraTokens("finally"); return PR_FINALLY; }
"float"             { escribirTiraTokens("float"); return PR_FLOAT; }
"for"               { escribirTiraTokens("for"); return PR_FOR; }
"goto"              { escribirTiraTokens("goto"); return PR_GOTO; }
"if"                { escribirTiraTokens("if"); return PR_IF; }
"implements"        { escribirTiraTokens("implements"); return PR_IMPLEMENTS; }
"import"            { escribirTiraTokens("import"); return PR_IMPORT; }
"instanceof"        { escribirTiraTokens("instanceof"); return PR_INSTANCEOF; }
"int"               { escribirTiraTokens("int"); return PR_INT; }
"interface"         { escribirTiraTokens("interface"); return PR_INTERFACE; }
"long"              { escribirTiraTokens("long"); return PR_LONG; }
"native"            { escribirTiraTokens("native"); return PR_NATIVE; }
"new"               { escribirTiraTokens("new"); return PR_NEW; }
"package"           { escribirTiraTokens("package"); return PR_PACKAGE; }
"private"           { escribirTiraTokens("private"); return PR_PRIVATE; }
"protected"         { escribirTiraTokens("protected"); return PR_PROTECTED; }
"public"            { escribirTiraTokens("public"); return PR_PUBLIC; }
"return"            { escribirTiraTokens("return"); return PR_RETURN; }
"short"             { escribirTiraTokens("short"); return PR_SHORT; }
"static"            { escribirTiraTokens("static"); return PR_STATIC; }
"strictfp"          { escribirTiraTokens("strictfp"); return PR_STRICTFP; }
"super"             { escribirTiraTokens("super"); return PR_SUPER; }
"switch"            { escribirTiraTokens("switch"); return PR_SWITCH; }
"synchronized"      { escribirTiraTokens("synchronized"); return PR_SYNCHRONIZED; }
"this"              { escribirTiraTokens("this"); return PR_THIS; }
"throw"             { escribirTiraTokens("throw"); return PR_THROW; }
"throws"            { escribirTiraTokens("throws"); return PR_THROWS; }
"transient"         { escribirTiraTokens("transient"); return PR_TRANSIENT; }
"try"               { escribirTiraTokens("try"); return PR_TRY; }
"void"              { escribirTiraTokens("void"); return PR_VOID; }
"volatile"          { escribirTiraTokens("volatile"); return PR_VOLATILE; }
"while"             { escribirTiraTokens("while"); return PR_WHILE; }

    /* literales reservados */
"true"              { escribirTiraTokens("true"); return PR_TRUE; }
"false"             { escribirTiraTokens("false"); return PR_FALSE; }
"null"              { escribirTiraTokens("null"); return PR_NULL; }
"var"               { escribirTiraTokens("var"); return PR_VAR; }
"yield"             { escribirTiraTokens("yield"); return PR_YIELD; }
"record"            { escribirTiraTokens("record"); return PR_RECORD; }
"sealed"            { escribirTiraTokens("sealed"); return PR_SEALED; }
"permits"           { escribirTiraTokens("permits"); return PR_PERMITS; }
"non-sealed"        { escribirTiraTokens("non-sealed"); return PR_NON_SEALED; }
"module"            { escribirTiraTokens("module"); return PR_MODULE; }
"requires"          { escribirTiraTokens("requires"); return PR_REQUIRES; }
"exports"           { escribirTiraTokens("exports"); return PR_EXPORTS; }
"opens"             { escribirTiraTokens("opens"); return PR_OPENS; }
"provides"          { escribirTiraTokens("provides"); return PR_PROVIDES; }
"uses"              { escribirTiraTokens("uses"); return PR_USES; }
"with"              { escribirTiraTokens("with"); return PR_WITH; }
"to"                { escribirTiraTokens("to"); return PR_TO; }
"transitive"        { escribirTiraTokens("transitive"); return PR_TRANSITIVE; }
"open"              { escribirTiraTokens("open"); return PR_OPEN; }


{ID}                {
                        char tokenId[300];
                        snprintf(tokenId, sizeof(tokenId), "id.\"%s\"", yytext);
                        escribirTiraTokens(tokenId);
                        ASIGNAR_VALOR_TOKEN(yytext);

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
#ifdef ANALIZADOR_SEMANTICO
                        if (esperaNombreClase) {
                            esperaNombreClase = 0;
                            if (yytext[0] >= 'A' && yytext[0] <= 'Z') {
                                registrarTipoSemantico(yytext);
                                return TIPO_IDENTIFICADOR;
                            }
                        }
                        if (esTipoSemantico(yytext))
                            return TIPO_IDENTIFICADOR;
#endif
                        return IDENTIFICADOR;
                    }
{NINT}              {
                        char tokenNum[300];
                        snprintf(tokenNum, sizeof(tokenNum), "nint.%s", yytext);
                        escribirTiraTokens(tokenNum);
                        ASIGNAR_VALOR_TOKEN(yytext);
                        return LIT_ENTERO;
                    }
{NLONG}             {
                        char tokenNum[300];
                        snprintf(tokenNum, sizeof(tokenNum), "nlong.%s", yytext);
                        escribirTiraTokens(tokenNum);
                        ASIGNAR_VALOR_TOKEN(yytext);
                        return LIT_LONG;
                    }
{NDOUBLE}           {
                        char tokenNum[300];
                        snprintf(tokenNum, sizeof(tokenNum), "ndouble.%s", yytext);
                        escribirTiraTokens(tokenNum);
                        ASIGNAR_VALOR_TOKEN(yytext);
                        return LIT_DOUBLE;
                    }
{NFLOAT}            {
                        char tokenNum[300];
                        snprintf(tokenNum, sizeof(tokenNum), "nfloat.%s", yytext);
                        escribirTiraTokens(tokenNum);
                        ASIGNAR_VALOR_TOKEN(yytext);
                        return LIT_FLOAT;
                    }

{CADENA}            { escribirTiraTokens("cadena"); ASIGNAR_VALOR_TOKEN(yytext); return LIT_CADENA; }
{CARACTER}          { escribirTiraTokens("caracter"); ASIGNAR_VALOR_TOKEN(yytext); return LIT_CARACTER; }

    /*  Aritmeticos */
"++"                { escribirTiraTokens("++"); return INCREMENTO; }
"--"                { escribirTiraTokens("--"); return DECREMENTO; }
"+"                 { escribirTiraTokens("+"); return '+'; }
"-"                 { escribirTiraTokens("-"); return '-'; }
"*"                 { escribirTiraTokens("*"); return '*'; }
"/"                 { escribirTiraTokens("/"); return '/'; }
"%"                 { escribirTiraTokens("%"); return '%'; }

    /* Relacionales */
"=="                { escribirTiraTokens("=="); return IGUAL_IGUAL; }
"!="                { escribirTiraTokens("!="); return DIFERENTE; }
"<="                { escribirTiraTokens("<="); return MENOR_IGUAL; }
">="                { escribirTiraTokens(">="); return MAYOR_IGUAL; }
"<"                 { escribirTiraTokens("<"); return '<'; }
">"                 { escribirTiraTokens(">"); return '>'; }

    /*  Logicos */
"&&"                { escribirTiraTokens("&&"); return Y_LOGICO; }
"||"                { escribirTiraTokens("||"); return O_LOGICO; }
"!"                 { escribirTiraTokens("!"); return '!'; }

    /* Nivel de bits */
">>>="              { escribirTiraTokens(">>>="); return DESP_DER_SIN_IGUAL; }
"<<="               { escribirTiraTokens("<<="); return DESP_IZQ_IGUAL; }
">>="               { escribirTiraTokens(">>="); return DESP_DER_IGUAL; }
">>>"               { escribirTiraTokens(">>>"); return DESP_DER_SIN; }
"<<"                { escribirTiraTokens("<<"); return DESP_IZQ; }
">>"                { escribirTiraTokens(">>"); return DESP_DER; }
"&"                 { escribirTiraTokens("&"); return '&'; }
"|"                 { escribirTiraTokens("|"); return '|'; }
"^"                 { escribirTiraTokens("^"); return '^'; }
"~"                 { escribirTiraTokens("~"); return '~'; }

    /*  Asignacion  */
"+="                { escribirTiraTokens("+="); return MAS_IGUAL; }
"-="                { escribirTiraTokens("-="); return MENOS_IGUAL; }
"*="                { escribirTiraTokens("*="); return POR_IGUAL; }
"/="                { escribirTiraTokens("/="); return DIV_IGUAL; }
"%="                { escribirTiraTokens("%="); return MOD_IGUAL; }
"&="                { escribirTiraTokens("&="); return Y_IGUAL; }
"|="                { escribirTiraTokens("|="); return O_IGUAL; }
"^="                { escribirTiraTokens("^="); return XOR_IGUAL; }
"="                 { escribirTiraTokens("="); return '='; }

    /* Otros */
"->"                { escribirTiraTokens("->"); return FLECHA; }
"::"                { escribirTiraTokens("::"); return DOBLE_DOSPUNTOS; }
"..."               { escribirTiraTokens("..."); return PUNTOS3; }
"?"                 { escribirTiraTokens("?"); return '?'; }
":"                 { escribirTiraTokens(":"); return ':'; }
"."                 { escribirTiraTokens("."); return '.'; }

    /*  Delimitadores */
"("                 { escribirTiraTokens("("); return '('; }
")"                 { escribirTiraTokens(")"); return ')'; }
"{"                 { escribirTiraTokens("{"); return '{'; }
"}"                 { escribirTiraTokens("}"); return '}'; }
"["                 { escribirTiraTokens("["); return '['; }
"]"                 { escribirTiraTokens("]"); return ']'; }
";"                 { escribirTiraTokens(";"); return ';'; }
","                 { escribirTiraTokens(","); return ','; }
"@"                 { escribirTiraTokens("@"); return '@'; }

    /*  Cualquier caracter no reconocido -> error lexico (no se envia al parser) */
{CARACTER_UTF8}     { escribirError(); }
.                   { escribirError(); }

<<EOF>>             { yylloc.first_line = yylloc.last_line = numLinea;
                      yylloc.first_column = yylloc.last_column = numColumna;
                      return 0; }

%%


int iniciarLexer(const char *archivo) {
    yyin = fopen(archivo, "r");
    tiraTokens = fopen("tokens.txt", "w");
    errores = fopen("errores.txt", "w");
    tablaSimbolos = fopen("tabla_simbolos.txt", "w");
    tSimb = NULL;
#ifdef ANALIZADOR_SEMANTICO
    cantidadTipos = 0;
    esperaNombreClase = 0;
    cargarTiposExternos();
#endif

    if (yyin == NULL || tiraTokens == NULL || errores == NULL || tablaSimbolos == NULL)
        return 0;

    /* Columnas separadas por tabulador: la interfaz las lee sin confundirse
       con lexemas largos o cadenas que tengan varios espacios. */
    fprintf(tiraTokens, "%-10s\t%-10s\t%-30s\t%-30s\n", "No linea", "Columna", "lexema", "token");
    fprintf(errores, "%-10s\t%-10s\t%-30s\n", "No linea", "Columna", "Descripcion");
    return 1;
}

void finalizarLexer(void) {
    if (tablaSimbolos != NULL) imprimir(tSimb);
    if (yyin != NULL) fclose(yyin);
    if (tiraTokens != NULL) fclose(tiraTokens);
    if (errores != NULL) fclose(errores);
    if (tablaSimbolos != NULL) fclose(tablaSimbolos);
}

void escribirTiraTokens(char token[]) {
    fprintf(tiraTokens, "%-10d\t%-10d\t%-30s\t%-30s\n", numLinea, colInicio, yytext, token);
}

void escribirError() {
    char msg[300];
    totalErroresLexicos++;
    snprintf(msg, sizeof(msg), "Error lexico, simbolo '%s' no definido", yytext);
    fprintf(errores, "%-10d\t%-10d\t%-40s\n", numLinea, colInicio, msg);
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
    fprintf(tablaSimbolos, "%-20s\t%-15s\t%-10s\n", "Lexema", "PrimeraLinea", "Cantidad");
    while (tSimb != NULL) {
        fprintf(tablaSimbolos, "%-20s\t%-15d\t%-10d\n", tSimb->nombre, tSimb->primeraLinea, tSimb->contador);
        tSimb = tSimb->sig;
    }
}

/* yyleng cuenta bytes; las columnas se cuentan en caracteres. */
static int contarCaracteres(const char *texto, int longitud) {
    int i;
    int caracteres = 0;
    for (i = 0; i < longitud; i++) {
        if ((texto[i] & 0xC0) != 0x80) caracteres++;
    }
    return caracteres;
}

void actualizarPosicion(int longitud) {
    colInicio = numColumna;
    numColumna += contarCaracteres(yytext, longitud);
    yylloc.first_line = yylloc.last_line = numLinea;
    yylloc.first_column = colInicio;
    yylloc.last_column = numColumna;
}
