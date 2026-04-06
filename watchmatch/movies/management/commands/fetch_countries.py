from django.core.management.base import BaseCommand
from django.conf import settings
import requests
import pycountry

from movies.models import Country


class Command(BaseCommand):
    help = "Загружает список стран с TMDB и сохраняет в базу"

    def handle(self, *args, **options):
        url = (f"https://api.themoviedb.org/3/configuration/countries"
               f"?api_key={settings.TMDB_API_KEY}")
        response = requests.get(url)
        data = response.json()

        for c in data:
            country = pycountry.countries.get(alpha_2=c['iso_3166_1'])
            if not country:
                continue

            ru_name = getattr(country, 'translations', {}).get('ru', country.name)

            Country.objects.update_or_create(
                iso_3166_1=c['iso_3166_1'],
                defaults={'name': ru_name}
            )

        self.stdout.write(self.style.SUCCESS("Страны успешно сохранены!"))
