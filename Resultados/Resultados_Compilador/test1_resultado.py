import sys
from javaruntime import javaTexto, javaSuma

class test1:
    @staticmethod
    def main(args):
        print('Hello, World!')
        num = 0
        a = 0
        b = 1
        c = 2.5
        d = 3.5
        e = 4.5
        f = 5.5
        g = 'A'
        h = 'B'
        print('Float values: ' + javaTexto(c) + ', ' + javaTexto(d) + '\n')
        str1 = 'Hello'
        if str1 == 'Hello':

            c = javaSuma(c, d)
        else:

            str1 = javaTexto(str1) + ' World'
        arr = [1, 2, 3, 4, 5]
        for n in arr:

            print('Array element: ' + javaTexto(n))
        while a < 5:

            print('Value of a: ' + javaTexto(a))
            a += 1

if __name__ == "__main__":
    test1.main(sys.argv[1:] if hasattr(sys, "argv") else [])
