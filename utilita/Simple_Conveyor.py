import os
import shutil
from tkinter import filedialog

# Configurazione
config = {}
with open('config.txt', 'r') as config_file:
    config_file = config_file.readlines()

    config['t_s'] = config_file[0].split('=')[1].strip('\n').encode()
    config['mode'] = config_file[1].split('=')[1]

# Scelta della cartella
if config['mode'].upper() == 'AUTO':
    directory = os.getcwd()
    list_file = os.listdir()
else:
    choice = input('''***Simple Modifier***
        
 Benvenuto
        
 1 Per selezionare la cartella;
        
 2 Per tutti i file della cartella.
        
 Fai la tua scelta...''')
    if int(choice) == 1:
        print('Seleziona la cartella')
        directory = filedialog.askdirectory(title='Choice Directory')
        list_file = os.listdir(directory)
        for i, file in enumerate(list_file):
            list_file[i] = directory + '/' + file
    else:
        directory = os.getcwd()
        list_file = os.listdir()

# File da non spostare
exclusion = ['Simple_Conveyor.py', '.idea', 'find', 'app.exe', 'Simple_Conveyor.exe', 'config.txt']

# Cerca il testo dentro ogni file e sposta quelli che lo contengono
for files in list_file:
    try:
        if files in exclusion:
            continue

        work_file = open(files, 'rb').readlines()

        for line in work_file:
            if config['t_s'] in line:
                if not os.path.exists('find'):
                    os.makedirs('find')
                shutil.move(directory + '\\' + files, directory + '\\find\\' + files)
    except:
        pass
