"""Generate translations/en.json, translations/pl.json, translations/da.json and strings.json.

Run: python scripts/gen_translations.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "xiaomi_s400"

BODY_TYPES = {
    "en": {
        "obese": "Obese", "overweight": "Overweight", "thick-set": "Thick-set",
        "lack-exercise": "Lack of exercise", "balanced": "Balanced",
        "balanced-muscular": "Balanced muscular", "skinny": "Skinny",
        "balanced-skinny": "Balanced skinny", "skinny-muscular": "Skinny muscular",
        "lean": "Lean", "underweight": "Underweight", "invisibly-obese": "Invisibly obese",
        "slim-muscular": "Slim & muscular", "slim": "Slim", "fit": "Fit", "muscular": "Muscular",
        "athletic": "Athletic",
    },
    "pl": {
        "obese": "Otyłość", "overweight": "Nadwaga", "thick-set": "Krępa",
        "lack-exercise": "Brak ruchu", "balanced": "Zrównoważona",
        "balanced-muscular": "Zrównoważona umięśniona", "skinny": "Szczupła",
        "balanced-skinny": "Zrównoważona szczupła", "skinny-muscular": "Szczupła umięśniona",
        "lean": "Wychudzona", "underweight": "Niedowaga", "invisibly-obese": "Ukryta otyłość",
        "slim-muscular": "Szczupła i umięśniona", "slim": "Szczupła", "fit": "Wysportowana",
        "muscular": "Umięśniona", "athletic": "Atletyczna",
    },
    "da": {
        "obese": "Svær overvægt", "overweight": "Overvægt", "thick-set": "Tætbygget",
        "lack-exercise": "Mangler motion", "balanced": "Balanceret",
        "balanced-muscular": "Balanceret muskuløs", "skinny": "Tynd",
        "balanced-skinny": "Balanceret tynd", "skinny-muscular": "Tynd og muskuløs",
        "lean": "Meget slank", "underweight": "Undervægt", "invisibly-obese": "Skjult overvægt",
        "slim-muscular": "Slank og muskuløs", "slim": "Slank", "fit": "Veltrænet", "muscular": "Muskuløs",
        "athletic": "Atletisk",
    },
}

T = {
    "en": {
        "flow_title": "{name}",
        "user_title": "Xiaomi S400 scale",
        "user_desc": "Pick a discovered scale or enter its Bluetooth MAC address. The scale must be in range of a Home Assistant Bluetooth adapter or an ESPHome Bluetooth proxy with `active: true`.",
        "address": "MAC address",
        "cred_title": "Login token",
        "cred_desc": "Scale {address}. Paste the 24 hex character **TOKEN** shown for this scale by Xiaomi-cloud-tokens-extractor (not the 32 character BLE KEY).",
        "token": "Token",
        "name": "Name",
        "token_desc": "24 hex characters, e.g. 0123456789abcdef01234567",
        "bindkey": "BLE key (optional)",
        "bindkey_desc": "32 hex characters (BLE KEY from the extractor). Optional, only needed for heart rate, which the scale sends in its broadcast instead of the GATT stream.",
        "invalid_bindkey": "BLE key must be exactly 32 hex characters",
        "reauth_title": "Token rejected",
        "reauth_desc": "The scale rejected the login token. This happens after the scale was reset or re-added in Mi Home. Extract the token again and paste it here.",
        "reconf_title": "Change keys",
        "method_title": "Token and BLE key",
        "method_desc": "The scale's keys are stored in your Xiaomi account. Log in once to fetch them, or paste them from Xiaomi-cloud-tokens-extractor.",
        "menu_cloud": "Log in with Xiaomi Home (QR code)",
        "menu_manual": "Enter keys manually",
        "scan_qr": "Open **Xiaomi Home** on your phone, tap the scan icon and scan this code, then approve the login. Use the account the scale is added to.\n\n![QR code]({qr})\n\nCode not showing? [Open the login page]({url}). The keys are only read, nothing is changed in your account.",
        "cloud_failed": "Xiaomi login failed or timed out. Try again, or enter the keys manually.",
        "cloud_not_found": "Logged in, but this scale isn't in that Xiaomi account. Check you used the account the scale was added to.",
        "invalid_mac": "Invalid MAC address (expected AA:BB:CC:DD:EE:FF)",
        "invalid_token": "Token must be exactly 24 hex characters",
        "already_configured": "This scale is already configured",
        "not_supported": "This device is not a Xiaomi S400",
        "reauth_successful": "Token updated",
        "reconfigure_successful": "Token updated",
        "person_type": "Person",
        "person_add": "Add person",
        "person_reconf": "Edit person",
        "person_title": "Person",
        "person_desc": "Map a scale user profile to a person. Pick someone from Home Assistant's people (their name is used unless you type another), or just type a name. Weigh in alone once and check the **Profile ID** sensor to find which number is yours.",
        "person_entity": "Home Assistant person",
        "name_required": "Pick a person or enter a name",
        "invalid_birthday": "Enter a valid date of birth",
        "options_title": "Mode",
        "options_desc": "The scale only stores its own evaluation (body composition, body score) and broadcasts heart rate when no one is connected during the weigh-in, so pick one:",
        "mode": "Mode",
        "mode_live": "Live: stay connected for live weight; body composition is estimated by formula, no body score or heart rate",
        "mode_after": "After weigh-in: connect about 12 s after each weigh-in; the scale's own body composition, body score and heart rate (no live weight). Keep the Xiaomi app from syncing first",
        "profile_id": "Scale profile ID",
        "sex": "Sex",
        "birthday": "Date of birth",
        "height": "Height",
        "profile_in_use": "Another person already uses this profile ID",
        "male": "Male",
        "female": "Female",
        "exceptions": {
            "clock_busy": "The clock is already being set.",
            "clock_on_scale": "Step off the scale first.",
            "clock_timeout": "Couldn't reach the scale. Tap it with your foot to wake it, then try again.",
            "clock_failed": "The scale didn't accept the time: {error}",
            "clock_bad_token": "The scale rejected the login token.",
            "clock_stopped": "The integration was stopped.",
        },
        "e": {
            "on_scale": "On scale", "stable": "Stable", "connected": "Connected",
            "live_weight": "Live weight", "weight": "Weight", "impedance": "Impedance",
            "impedance_low": "Impedance low", "profile_id": "Profile ID", "heart_rate": "Heart rate",
            "last_measurement": "Last measurement", "last_error": "Last error",
            "sync_clock": "Sync clock", "battery_low": "Battery",
            "raw_final": "Raw final frame", "firmware_version": "Firmware version", "bmi": "BMI", "fat_percent": "Body fat",
            "water_percent": "Water", "protein_percent": "Protein", "muscle_mass": "Muscle mass",
            "bone_mass": "Bone mass", "visceral_fat": "Visceral fat", "bmr": "Basal metabolism",
            "metabolic_age": "Metabolic age", "ideal_weight": "Ideal weight", "body_type": "Body type",
            "body_score": "Body score", "fat_mass": "Fat mass",
        },
    },
    "pl": {
        "flow_title": "{name}",
        "user_title": "Waga Xiaomi S400",
        "user_desc": "Wybierz wykrytą wagę lub wpisz jej adres MAC. Waga musi być w zasięgu adaptera Bluetooth Home Assistanta albo proxy Bluetooth ESPHome z `active: true`.",
        "address": "Adres MAC",
        "cred_title": "Token logowania",
        "cred_desc": "Waga {address}. Wklej 24-znakowy **TOKEN** tej wagi z Xiaomi-cloud-tokens-extractor (nie 32-znakowy BLE KEY).",
        "token": "Token",
        "name": "Nazwa",
        "token_desc": "24 znaki hex, np. 0123456789abcdef01234567",
        "bindkey": "BLE KEY (opcjonalnie)",
        "bindkey_desc": "32 znaki hex (BLE KEY z extractora). Opcjonalny, potrzebny tylko do tętna, które waga wysyła w rozgłoszeniu, a nie przez połączenie GATT.",
        "invalid_bindkey": "BLE KEY musi mieć dokładnie 32 znaki hex",
        "reauth_title": "Token odrzucony",
        "reauth_desc": "Waga odrzuciła token. Dzieje się tak po resecie wagi albo ponownym dodaniu jej w Mi Home. Wyciągnij token jeszcze raz i wklej go tutaj.",
        "reconf_title": "Zmień klucze",
        "method_title": "Token i BLE KEY",
        "method_desc": "Klucze wagi są zapisane na koncie Xiaomi. Zaloguj się raz, żeby je pobrać, albo wklej je z Xiaomi-cloud-tokens-extractor.",
        "menu_cloud": "Zaloguj przez Xiaomi Home (kod QR)",
        "menu_manual": "Wpisz klucze ręcznie",
        "scan_qr": "Otwórz **Xiaomi Home** na telefonie, stuknij ikonę skanowania, zeskanuj kod i zatwierdź logowanie. Użyj konta, do którego dodana jest waga.\n\n![Kod QR]({qr})\n\nKod się nie wyświetla? [Otwórz stronę logowania]({url}). Klucze są tylko odczytywane, nic nie jest zmieniane na koncie.",
        "cloud_failed": "Logowanie do Xiaomi nie powiodło się lub wygasło. Spróbuj ponownie albo wpisz klucze ręcznie.",
        "cloud_not_found": "Zalogowano, ale tej wagi nie ma na tym koncie Xiaomi. Sprawdź, czy to konto, do którego dodano wagę.",
        "invalid_mac": "Nieprawidłowy adres MAC (oczekiwany AA:BB:CC:DD:EE:FF)",
        "invalid_token": "Token musi mieć dokładnie 24 znaki hex",
        "already_configured": "Ta waga jest już skonfigurowana",
        "not_supported": "To urządzenie nie jest wagą Xiaomi S400",
        "reauth_successful": "Token zaktualizowany",
        "reconfigure_successful": "Token zaktualizowany",
        "person_type": "Osoba",
        "person_add": "Dodaj osobę",
        "person_reconf": "Edytuj osobę",
        "person_title": "Osoba",
        "person_desc": "Przypisz profil użytkownika wagi do osoby. Wybierz kogoś z osób Home Assistanta (użyta zostanie jego nazwa, chyba że wpiszesz inną) albo po prostu wpisz imię. Zważ się raz samodzielnie i sprawdź sensor **ID profilu**, żeby poznać swój numer.",
        "person_entity": "Osoba w Home Assistant",
        "name_required": "Wybierz osobę albo wpisz imię",
        "invalid_birthday": "Wpisz prawidłową datę urodzenia",
        "options_title": "Tryb",
        "options_desc": "Waga zapisuje własną ocenę (skład ciała, wynik) i rozgłasza tętno tylko wtedy, gdy podczas ważenia nikt nie jest połączony, więc wybierz:",
        "mode": "Tryb",
        "mode_live": "Na żywo: stałe połączenie i waga na żywo; skład ciała szacowany wzorem, bez wyniku ciała i tętna",
        "mode_after": "Po ważeniu: połączenie ok. 12 s po każdym ważeniu; własny skład ciała wagi, wynik ciała i tętno (bez wagi na żywo). Nie pozwól aplikacji Xiaomi zsynchronizować pierwszej",
        "profile_id": "ID profilu na wadze",
        "sex": "Płeć",
        "birthday": "Data urodzenia",
        "height": "Wzrost",
        "profile_in_use": "Inna osoba używa już tego ID profilu",
        "male": "Mężczyzna",
        "female": "Kobieta",
        "exceptions": {
            "clock_busy": "Zegar jest już ustawiany.",
            "clock_on_scale": "Najpierw zejdź z wagi.",
            "clock_timeout": "Nie udało się połączyć z wagą. Dotknij jej stopą, żeby ją wybudzić, i spróbuj ponownie.",
            "clock_failed": "Waga nie przyjęła czasu: {error}",
            "clock_bad_token": "Waga odrzuciła token.",
            "clock_stopped": "Integracja została zatrzymana.",
        },
        "e": {
            "on_scale": "Na wadze", "stable": "Stabilny pomiar", "connected": "Połączona",
            "live_weight": "Waga na żywo", "weight": "Waga", "impedance": "Impedancja",
            "impedance_low": "Impedancja niska", "profile_id": "ID profilu", "heart_rate": "Tętno",
            "last_measurement": "Ostatni pomiar", "last_error": "Ostatni błąd",
            "sync_clock": "Ustaw zegar", "battery_low": "Bateria",
            "raw_final": "Surowa ramka końcowa", "firmware_version": "Wersja oprogramowania", "bmi": "BMI", "fat_percent": "Tłuszcz",
            "water_percent": "Woda", "protein_percent": "Białko", "muscle_mass": "Masa mięśni",
            "bone_mass": "Masa kości", "visceral_fat": "Tłuszcz trzewny", "bmr": "Podstawowa przemiana materii",
            "metabolic_age": "Wiek metaboliczny", "ideal_weight": "Waga idealna", "body_type": "Typ sylwetki",
            "body_score": "Wynik ciała", "fat_mass": "Masa tłuszczu",
        },
    },
    "da": {
        "flow_title": "{name}",
        "user_title": "Xiaomi S400-vægt",
        "user_desc": "Vælg en fundet vægt, eller skriv dens Bluetooth-MAC-adresse. Vægten skal være inden for rækkevidde af en Bluetooth-adapter i Home Assistant eller en ESPHome Bluetooth-proxy med `active: true`.",
        "address": "MAC-adresse",
        "cred_title": "Login-token",
        "cred_desc": "Vægt {address}. Indsæt vægtens **TOKEN** på 24 hex-tegn fra Xiaomi-cloud-tokens-extractor (ikke BLE KEY på 32 tegn).",
        "token": "Token",
        "name": "Navn",
        "token_desc": "24 hex-tegn, f.eks. 0123456789abcdef01234567",
        "bindkey": "BLE-nøgle (valgfri)",
        "bindkey_desc": "32 hex-tegn (BLE KEY fra extractoren). Valgfri og kun nødvendig til pulsen, som vægten udsender i stedet for at sende den over forbindelsen.",
        "invalid_bindkey": "BLE-nøglen skal være præcis 32 hex-tegn",
        "reauth_title": "Token afvist",
        "reauth_desc": "Vægten afviste login-tokenet. Det sker, når vægten er blevet nulstillet eller tilføjet igen i Mi Home. Hent tokenet igen, og indsæt det her.",
        "reconf_title": "Skift nøgler",
        "method_title": "Token og BLE-nøgle",
        "method_desc": "Vægtens nøgler ligger på din Xiaomi-konto. Log ind én gang for at hente dem, eller indsæt dem fra Xiaomi-cloud-tokens-extractor.",
        "menu_cloud": "Log ind med Xiaomi Home (QR-kode)",
        "menu_manual": "Indtast nøgler manuelt",
        "scan_qr": "Åbn **Xiaomi Home** på telefonen, tryk på scan-ikonet, scan koden, og godkend login. Brug den konto, vægten er tilføjet til.\n\n![QR-kode]({qr})\n\nVises koden ikke? [Åbn login-siden]({url}). Nøglerne bliver kun læst, og intet ændres på din konto.",
        "cloud_failed": "Login hos Xiaomi mislykkedes eller udløb. Prøv igen, eller indtast nøglerne manuelt.",
        "cloud_not_found": "Du er logget ind, men vægten findes ikke på den Xiaomi-konto. Tjek, at du brugte den konto, vægten er tilføjet til.",
        "invalid_mac": "Ugyldig MAC-adresse (skal være AA:BB:CC:DD:EE:FF)",
        "invalid_token": "Tokenet skal være præcis 24 hex-tegn",
        "already_configured": "Vægten er allerede sat op",
        "not_supported": "Enheden er ikke en Xiaomi S400",
        "reauth_successful": "Token opdateret",
        "reconfigure_successful": "Token opdateret",
        "person_type": "Person",
        "person_add": "Tilføj person",
        "person_reconf": "Rediger person",
        "person_title": "Person",
        "person_desc": "Knyt en brugerprofil på vægten til en person. Vælg en af personerne i Home Assistant (deres navn bruges, hvis du ikke skriver et andet), eller skriv bare et navn. Vej dig alene én gang, og se på sensoren **Profil-ID**, hvilket nummer der er dit.",
        "person_entity": "Person i Home Assistant",
        "name_required": "Vælg en person, eller skriv et navn",
        "invalid_birthday": "Indtast en gyldig fødselsdato",
        "options_title": "Tilstand",
        "options_desc": "Vægten gemmer kun sin egen vurdering (kropssammensætning og kropsscore) og udsender kun pulsen, når ingen er forbundet under vejningen, så vælg én:",
        "mode": "Tilstand",
        "mode_live": "Live: forbliver forbundet og viser vægten live; kropssammensætning beregnes med en formel, uden kropsscore og puls",
        "mode_after": "Efter vejning: forbinder ca. 12 sekunder efter hver vejning og henter vægtens egen kropssammensætning, kropsscore og puls (ingen live-vægt). Undgå, at Xiaomi-appen synkroniserer først",
        "profile_id": "Profil-ID på vægten",
        "sex": "Køn",
        "birthday": "Fødselsdato",
        "height": "Højde",
        "profile_in_use": "En anden person bruger allerede dette profil-ID",
        "male": "Mand",
        "female": "Kvinde",
        "exceptions": {
            "clock_busy": "Uret er allerede ved at blive indstillet.",
            "clock_on_scale": "Træd ned fra vægten først.",
            "clock_timeout": "Kunne ikke få forbindelse til vægten. Væk den med et tryk med foden, og prøv igen.",
            "clock_failed": "Vægten accepterede ikke tiden: {error}",
            "clock_bad_token": "Vægten afviste login-tokenet.",
            "clock_stopped": "Integrationen blev stoppet.",
        },
        "e": {
            "on_scale": "På vægten", "stable": "Stabil", "connected": "Forbundet",
            "live_weight": "Live-vægt", "weight": "Vægt", "impedance": "Impedans",
            "impedance_low": "Impedans lav", "profile_id": "Profil-ID", "heart_rate": "Puls",
            "last_measurement": "Seneste måling", "last_error": "Seneste fejl", "sync_clock": "Synkroniser ur",
            "battery_low": "Batteri",
            "raw_final": "Rå slutdata", "firmware_version": "Firmwareversion", "bmi": "BMI", "fat_percent": "Fedtprocent",
            "water_percent": "Vand", "protein_percent": "Protein", "muscle_mass": "Muskelmasse",
            "bone_mass": "Knoglemasse", "visceral_fat": "Visceralt fedt", "bmr": "Hvilestofskifte",
            "metabolic_age": "Metabolisk alder", "ideal_weight": "Idealvægt", "body_type": "Kropstype",
            "body_score": "Kropsscore", "fat_mass": "Fedtmasse",
        },
    },
}

BINARY = {"on_scale", "stable", "connected", "battery_low"}
BUTTON = {"sync_clock"}


def build(lang: str) -> dict:
    t = T[lang]
    token_schema = {"data": {"token": t["token"]}, "data_description": {"token": t["token_desc"]}}
    keys_schema = {
        "data": {"token": t["token"], "bindkey": t["bindkey"]},
        "data_description": {"token": t["token_desc"], "bindkey": t["bindkey_desc"]},
    }
    person_step = {
        "title": t["person_title"],
        "description": t["person_desc"],
        "data": {
            "person_entity": t["person_entity"], "name": t["name"], "profile_id": t["profile_id"], "sex": t["sex"],
            "birthday": t["birthday"], "height": t["height"],
        },
    }
    entity: dict = {"binary_sensor": {}, "button": {}, "sensor": {}}
    for key, name in t["e"].items():
        platform = "binary_sensor" if key in BINARY else "button" if key in BUTTON else "sensor"
        entity[platform][key] = {"name": name}
    entity["sensor"]["body_type"]["state"] = BODY_TYPES[lang]
    return {
        "config": {
            "flow_title": t["flow_title"],
            "step": {
                "user": {"title": t["user_title"], "description": t["user_desc"], "data": {"address": t["address"]}},
                "credentials": {
                    "title": t["cred_title"], "description": t["cred_desc"],
                    "data": {"token": t["token"], "bindkey": t["bindkey"], "name": t["name"]},
                    "data_description": {"token": t["token_desc"], "bindkey": t["bindkey_desc"]},
                },
                "reauth_confirm": {"title": t["reauth_title"], "description": t["reauth_desc"], **token_schema},
                "method": {
                    "title": t["method_title"], "description": t["method_desc"],
                    "menu_options": {"cloud": t["menu_cloud"], "credentials": t["menu_manual"]},
                },
                "reauth": {
                    "title": t["reauth_title"], "description": t["reauth_desc"],
                    "menu_options": {"cloud": t["menu_cloud"], "reauth_confirm": t["menu_manual"]},
                },
                "reconfigure": {
                    "title": t["reconf_title"],
                    "menu_options": {"cloud": t["menu_cloud"], "reconfigure_keys": t["menu_manual"]},
                },
                "reconfigure_keys": {"title": t["reconf_title"], **keys_schema},
                "cloud": {"title": t["menu_cloud"]},
            },
            "progress": {"scan_qr": t["scan_qr"]},
            "error": {
                "invalid_mac": t["invalid_mac"],
                "invalid_token": t["invalid_token"],
                "invalid_bindkey": t["invalid_bindkey"],
                "cloud_failed": t["cloud_failed"],
                "cloud_not_found": t["cloud_not_found"],
            },
            "abort": {
                "already_configured": t["already_configured"],
                "not_supported": t["not_supported"],
                "reauth_successful": t["reauth_successful"],
                "reconfigure_successful": t["reconfigure_successful"],
            },
        },
        "config_subentries": {
            "person": {
                "entry_type": t["person_type"],
                "initiate_flow": {"user": t["person_add"], "reconfigure": t["person_reconf"]},
                "step": {"user": person_step, "reconfigure": person_step},
                "error": {"profile_in_use": t["profile_in_use"], "name_required": t["name_required"],
                          "invalid_birthday": t["invalid_birthday"]},
                "abort": {"reconfigure_successful": t["reconfigure_successful"]},
            }
        },
        "options": {
            "step": {
                "init": {"title": t["options_title"], "description": t["options_desc"], "data": {"mode": t["mode"]}}
            }
        },
        "selector": {
            "sex": {"options": {"male": t["male"], "female": t["female"]}},
            "mode": {"options": {"live": t["mode_live"], "after": t["mode_after"]}},
        },
        "entity": entity,
        "exceptions": {key: {"message": message} for key, message in t["exceptions"].items()},
    }


def main() -> None:
    (ROOT / "translations").mkdir(exist_ok=True)
    for lang in T:
        data = json.dumps(build(lang), ensure_ascii=False, indent=2) + "\n"
        (ROOT / "translations" / f"{lang}.json").write_text(data, encoding="utf-8")
        if lang == "en":
            (ROOT / "strings.json").write_text(data, encoding="utf-8")


if __name__ == "__main__":
    main()
