from django.core.management.base import BaseCommand
from django.db import close_old_connections
from django.conf import settings
import requests
from django.db import transaction
import logging

from movies.models import Movie


logging.getLogger('urllib3').setLevel(logging.WARNING)


class Command(BaseCommand):
    help = 'Перепроверяет параметры'

    def add_arguments(self, parser):
        parser.add_argument(
            '--param',
            type=str,
            default=None,
            help='Какое поле проверять?'
        )
        parser.add_argument(
            '--num',
            type=int,
            default=None,
            help='С какого фильма начать?'
        )

    def handle(self, *args, **options):
        try:
            movies_edited = 0
            movies_edited_all = 0
            param = options['param']
            num = options['num']
            to_update = []

            movies = Movie.objects.all()

            if param is None:
                raise ValueError(
                    'Задайте значение --param'
                )

            if num:
                movies = movies[num:]

            for movie in movies:
                self.stdout.write(self.style.WARNING(
                    f"{movies_edited + 1} фильм {movie.title}"
                ))

                detail_url = (f"https://api.themoviedb.org/3/movie/{movie.id}"
                              f"?api_key={settings.TMDB_API_KEY}&language=ru-RU")
                detail_resp = requests.get(detail_url)

                if detail_resp.status_code != 200:
                    self.stdout.write(self.style.WARNING(
                        f"\n\nОшибка для movie {movie.id}: {detail_resp.status_code}"
                    ))
                    break

                detail = detail_resp.json()

                movie.vote_count = detail.get(param, 0)
                to_update.append(movie)
                movies_edited += 1

                if movies_edited == 100:
                    close_old_connections()
                    with transaction.atomic():
                        Movie.objects.bulk_update(to_update, [param])

                    movies_edited_all += movies_edited

                    self.stdout.write(self.style.SUCCESS(
                        f"\nИзменено {movies_edited_all} фильмов"
                    ))
                    self.stdout.write(self.style.SUCCESS(
                        "------------------------------------------"
                    ))

                    to_update = []
                    movies_edited = 0

            if to_update:
                close_old_connections()
                with transaction.atomic():
                    Movie.objects.bulk_update(to_update, [param])

                movies_edited_all += movies_edited

                self.stdout.write(self.style.SUCCESS(
                    f"\nИзменено {movies_edited_all} фильмов"
                ))

        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING(
                "\n⛔  Загрузка остановлена пользователем."
            ))
