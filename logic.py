from random import randint
import requests
token = "65d7338063a6429f8b0e866987e2ecd2"

class Pokemon:
    pokemons = {}

    # Инициализация объекта (конструктор)
    def __init__(self, pokemon_trainer):

        self.pokemon_trainer = pokemon_trainer

        self.pokemon_number = randint(1, 1000)
        self.img = self.get_img()
        self.name = self.get_name()

        Pokemon.pokemons[pokemon_trainer] = self

    # Метод для получения картинки покемона через API
    def get_img(self):
        url = f'https://pokeapi.co/api/v2/pokemon/{self.pokemon_number}'
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            return (data['sprites']['other']['home']['front_default']) 
        else:
            return "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcT5Eh0rFW04quLr4JBvSl5XdZKPEXRWqPi1rGG-jHskArWBrdN0unjDjD6GWKIyhdjVHwndv64Qk5oVoETA5rKBZWHgy_ssvC1DgHKbWQ&s=10"
    
    # Метод для получения имени покемона через API
    def get_name(self):
        url = f"https://pokeapi.co/api/v2/pokemon/{self.pokemon_number}"
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            return data["forms"][0]["name"]
        else:
            return "Pikachu"

    # Метод класса для получения информации
    def info(self):
        return f"Имя твоего покеомона: {self.name}"

    # Метод класса для получения картинки покемона
    def show_img(self):
        return self.img
