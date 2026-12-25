def test():
    user_input = input("The agent would like to run the following command: " "\n" "enter 1 for yes and 2 for no: ")
    if user_input == '1':
        print("allowed") 
    else:
        print("denied ") 

test()