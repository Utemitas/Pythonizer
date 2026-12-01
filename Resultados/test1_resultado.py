import sys

class test1:
    @staticmethod
    def main(args):
        
        print("Hello, World!")
        num = 0
        a = 0
        b = 1
        c = 2.5
        d = 3.5
        e = 4.5
        f = 5.5
        g = 'A'
        h = 'B'
        print(str(str(str(str("Float values: ") + str(c)) + str(", ")) + str(d)) + str("\n"))
        str1 = "Hello"
        if str1 == "Hello":
            
            c = c + d
        else:
            
            str1 = str(str1) + str(" World")
        arr = [1, 2, 3, 4, 5]
        for n in arr:
            
            print(str("Array element: ") + str(n))
        while a < 5:
            
            print(str("Value of a: ") + str(a))
            ((a := a + 1) - 1)


if __name__ == "__main__":
    test1.main(sys.argv[1:] if hasattr(sys, "argv") else [])
