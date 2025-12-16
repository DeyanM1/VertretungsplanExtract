import datetime
import json
import re
from dataclasses import dataclass
from typing import Any

import requests
from bs4 import BeautifulSoup
from rich.console import Console
from rich.prompt import Prompt
from rich.table import Table


@dataclass
class Entry:
    klasse: str
    hour: str
    vertreter: str
    fach: str
    fachNeu: str
    raum: str
    art: str
    text: str

    def ret(self):
        return self.klasse, self.hour, self.vertreter, self.fach, self.fachNeu, self.raum, self.art, self.text




def getClassesList() -> dict[str, int]:

    url = "https://arg-heusenstamm.de/vertretungsplan/allgemein/frames/navbar.htm"  # Replace with your website URL
    page = requests.get(url)

    soup = BeautifulSoup(page.text, "html.parser")
    scriptTag = soup.find_all("script")[1]
    classes: list[str] = []

    if scriptTag.string:  # make sure it's not None
        scriptText = scriptTag.string
        match = re.search(r'var classes\s*=\s*(\[[^\]]*\])', scriptText)
        if match:
            classes = json.loads(match.group(1))
    else:
        print("No script content found")

    classesDict: dict[str, int] = {cls: i+1 for i, cls in enumerate(classes)}
    
    return classesDict

def getCurrentWeekNumber() -> int:
    today = datetime.datetime.today()
    weekNum = today.isocalendar().week

    return weekNum

def getDataFromClass(className: str, classesDict: dict[str, int]) -> dict[str, dict[int, Entry]]:
    """
    Montag = [index: [Stunde, Vertreter, Fach, Raum, Art]]
    """
    classIndex = classesDict.get(className)

    linkIndex = f"0000{classIndex}" if len(str(classIndex)) < 2 else f"000{classIndex}"
    weeknum = getCurrentWeekNumber()

    url = f"https://arg-heusenstamm.de/vertretungsplan/allgemein/{weeknum}/w/w{linkIndex}.htm"
    page = requests.get(url)

    soup = BeautifulSoup(page.text, "html.parser")
    
    days: dict[str, dict[int, Entry]] = {
        "Montag": {},
        "Dienstag": {},
        "Mittwoch": {},
        "Donnerstag": {},
        "Freitag": {}
    }

    day_anchors = {
        "Montag": "1",
        "Dienstag": "2",
        "Mittwoch": "3",
        "Donnerstag": "4",
        "Freitag": "5"
    }

    for day_name, anchor_name in day_anchors.items():
        anchor = soup.find('a', attrs={'name': anchor_name})
        
        if anchor:
            table = anchor.find_next('table', class_='subst')
            
            if table:
                rows = table.find_all('tr', class_='list')
                
                
                row_index = 0
                for row in rows:
                    cols = row.find_all('td')
                    if not cols: 
                        continue 

                    def get_text(col: Any) -> str:
                        return col.get_text(strip=True)

                    # 0: Klasse (09F)
                    # 1: Stunde (5 - 6)
                    # 2: Vertreter (Fr. Brandis)
                    # 3: Fach (M) - The original subject
                    # 4: (Fach) - The new subject
                    # 5: Raum (---)
                    # 6: Art (Entfall)>
                    # 7: Text

                    entry = Entry(get_text(cols[0]), get_text(cols[1]), get_text(cols[2]), get_text(cols[3]), get_text(cols[4]), get_text(cols[5]), get_text(cols[6]), get_text(cols[7]))


                    # Add to dictionary
                    days[day_name][row_index] = entry
                    row_index += 1

    return days




def printAllDays(days: dict[str, dict[int, Entry]]):
    console = Console()

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Klasse")
    table.add_column("Stunde")
    table.add_column("Vertreter")
    table.add_column("Fach (Alt)")
    table.add_column("Fach (Neu)")
    table.add_column("Raum")
    table.add_column("Art")
    table.add_column("Info")


    for day in days:
        for index in days[day]:
            table.add_row(f"{day}", "", "", "", "", "", "", "", )
            table.add_row(*days[day][index].ret())
            


    console.print(table)

def printDay(days: dict[str, dict[int, Entry]], dayName: str):
    console = Console()

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Klasse")
    table.add_column("Stunde")
    table.add_column("Vertreter")
    table.add_column("Fach (Alt)")
    table.add_column("Fach (Neu)")
    table.add_column("Raum")
    table.add_column("Art")
    table.add_column("Info")

    day: dict[int, Entry] = days[dayName]
    for index in day:
        table.add_row(f"{dayName}", "", "", "", "", "", "", "", )
        table.add_row(*day[index].ret())
    
    console.print(table)


def main():
    classes = getClassesList()

    klasse = Prompt.ask("Enter classname")
    data = getDataFromClass(klasse, classes)
    printAllDays(data)
    printDay(data, "Mittwoch")



if __name__ == "__main__":
    main()