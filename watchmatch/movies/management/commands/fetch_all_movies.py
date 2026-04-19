from django.core.management.base import BaseCommand
from django.db import connections
from django.conf import settings
import requests
from django.db import transaction
import logging

from movies.models import Movie, Genre, Country


logging.getLogger('urllib3').setLevel(logging.WARNING)


class Command(BaseCommand):
    help = "Загружает все фильмы с TMDB (только с русским описанием и постером)"

    def add_arguments(self, parser):
        parser.add_argument(
            '--year', type=int, default=None,
            help="Год релиза"
        )

        parser.add_argument(
            '--month', type=int, default=None,
            help='Месяц'
        )

    def handle(self, *args, **options):
        try:
            stop_pages = 500
            movies_added = 0
            year_start = options['year']
            month = options['month']

            if month is None:
                month_start = 1
            else:
                month_start = month

            for year in range(year_start, 2027):
                self.stdout.write(self.style.SUCCESS(
                    f"\n{year} год"
                ))
                for month in range(month_start, 13):
                    total_pages = 500
                    self.stdout.write(self.style.SUCCESS(
                        f"\n- {month} месяц"
                    ))
                    page = 1
                    while True:
                        movies_page_added = 0
                        if month == 12:
                            url = (
                                "https://api.themoviedb.org/3/discover/movie?"
                                f"api_key={settings.TMDB_API_KEY}&"
                                f"language=ru-RU&"
                                f"page={page}&"
                                f"primary_release_date.gte={year}-{month}-01&"
                                f"primary_release_date.lte={year}-{month}-31&"
                                f"sort_by=primary_release_date.asc"
                            )
                        else:
                            url = (
                                "https://api.themoviedb.org/3/discover/movie?"
                                f"api_key={settings.TMDB_API_KEY}&"
                                f"language=ru-RU&"
                                f"page={page}&"
                                f"primary_release_date.gte={year}-{month}-01&"
                                f"primary_release_date.lte={year}-{month + 1}-01&"
                                f"sort_by=primary_release_date.asc"
                            )

                        response = requests.get(url)
                        if response.status_code != 200:
                            self.stdout.write(self.style.ERROR(
                                f"❌❌❌ Ошибка TMDB: {response.status_code}"
                            ))
                            break

                        data = response.json()
                        results = data.get("results", [])
                        if data.get("total_pages", 1) <= 500:
                            total_pages = data.get("total_pages", 1)

                        self.stdout.write(self.style.SUCCESS(
                            f"\n-- Страница {page}/{total_pages}"
                        ))

                        if not results:
                            break

                        movies_to_create = []
                        genres_to_create = {}
                        country_to_create = {}
                        for movie in results:
                            self.stdout.write(self.style.SUCCESS(
                                "\n------- Обработка фильма"
                            ))
                            detail_url = (
                                f"https://api.themoviedb.org/3/movie/{movie['id']}"
                                f"?api_key={settings.TMDB_API_KEY}&language=ru-RU"
                            )
                            detail_resp = requests.get(detail_url)

                            if detail_resp.status_code != 200:
                                continue
                            detail = detail_resp.json()
                            self.stdout.write(self.style.SUCCESS(
                                f"------- Фильм «{detail['title']} "
                                f"({str(detail['release_date'])[:4]})» получен"
                            ))

                            if (not detail.get('overview')
                                    or not detail.get('poster_path')):
                                self.stdout.write(self.style.SUCCESS(
                                    "------- Фильм не подходит"
                                ))
                                continue

                            poster_path = \
                                (f"https://image.tmdb.org/t/p/original"
                                 f"{detail.get('poster_path')}") \
                                if detail.get('poster_path') else None

                            backdrop_path = \
                                (f"https://image.tmdb.org/t/p/original"
                                 f"{detail.get('backdrop_path')}") \
                                if detail.get('backdrop_path') else None

                            adult = 1 if detail['adult'] else 0

                            movies_to_create.append(Movie(
                                id=detail['id'],
                                title=detail['title'],
                                original_title=detail['original_title'],
                                adult=adult,
                                vote_average=detail['vote_average'],
                                overview=detail['overview'],
                                release_date=detail['release_date'],
                                poster_path=poster_path,
                                backdrop_path=backdrop_path,
                            ))

                            genre_ids = [d['id'] for d in detail.get('genres', [])]
                            genres_to_create[detail['id']] = genre_ids

                            country_ids = \
                                [d['iso_3166_1']
                                 for d in detail.get('production_countries', [])]
                            country_to_create[detail['id']] = country_ids

                            self.stdout.write(self.style.SUCCESS(
                                f"\n--- Фмльм «{detail['title']} "
                                f"({str(detail['release_date'])[:4]})» обработан"
                            ))

                            movies_page_added += 1

                        connections['default'].close_if_unusable_or_obsolete()
                        with transaction.atomic():
                            Movie.objects.bulk_create(
                                movies_to_create,
                                ignore_conflicts=True
                            )

                        movies_added += len(movies_to_create)

                        relations_to_create = []

                        for tmdb_id, genre_ids in genres_to_create.items():
                            try:
                                movie = Movie.objects.get(id=tmdb_id)
                            except Movie.DoesNotExist:
                                continue

                            for gid in genre_ids:
                                try:
                                    relations_to_create.append(
                                        Movie.genres.through(
                                            movie_id=movie.id,
                                            genre_id=gid
                                        )
                                    )
                                except Genre.DoesNotExist:
                                    continue

                        with transaction.atomic():
                            Movie.genres.through.objects.bulk_create(
                                relations_to_create,
                                ignore_conflicts=True
                            )

                        relations_to_create_2 = []

                        for tmdb_id, country_ids in country_to_create.items():
                            try:
                                movie = Movie.objects.get(pk=tmdb_id)
                            except Movie.DoesNotExist:
                                continue

                            for ciso in country_ids:
                                try:
                                    relations_to_create_2.append(
                                        Movie.countries.through(
                                            movie_id=movie.id,
                                            country_id=ciso
                                        )
                                    )
                                except Country.DoesNotExist:
                                    continue

                        with transaction.atomic():
                            Movie.countries.through.objects.bulk_create(
                                relations_to_create_2,
                                ignore_conflicts=True
                            )

                        self.stdout.write(self.style.SUCCESS(
                            f"\n✅  Страница {page}/{total_pages} обработана"
                        ))
                        self.stdout.write(self.style.SUCCESS(
                            f"🎦 Добавлено {movies_page_added} с данной страницы"
                        ))
                        page += 1

                        if stop_pages and page > stop_pages:
                            self.stdout.write(self.style.WARNING(
                                f"Достигнута страница {total_pages}"
                            ))
                            break

                month_start = 1

        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING(
                "\n⛔  Загрузка остановлена пользователем."
            ))

        finally:
            self.stdout.write(self.style.SUCCESS(
                f"Фильмы успешно добавлены: {movies_added}"))
