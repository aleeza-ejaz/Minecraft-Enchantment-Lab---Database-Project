import os
from dataclasses import dataclass
import mysql.connector
from dotenv import load_dotenv

load_dotenv()  # Loads variables from .env


@dataclass(frozen=True)
class Env:
    ENCHANT_DB_HOST: str = os.getenv("ENCHANT_DB_HOST", "localhost")
    ENCHANT_DB_PORT: int = int(os.getenv("ENCHANT_DB_PORT", "3306"))
    ENCHANT_DB_USER: str = os.getenv("ENCHANT_DB_USER", "root")
    ENCHANT_DB_PASSWORD: str = os.getenv("ENCHANT_DB_PASSWORD", "your_password")  # update "your_password" with your password for MySQL
    ENCHANT_DB_NAME: str = os.getenv("ENCHANT_DB_NAME", "enchantments")


env = Env()