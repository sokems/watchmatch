from django.core.management.base import BaseCommand
import logging

from movies.models import Movie

logging.getLogger('urllib3').setLevel(logging.WARNING)


class Command(BaseCommand):
    help = 'Удалить фильмы'

    def add_arguments(self, parser):
        parser.add_argument(
            '--num',
            type=int,
            default=None,
            help='Значение параметра'
        )

    def handle(self, *args, **options):
        try:
            num = options['num']

            if num is None:
                raise ValueError(
                    'Задайте значение --num'
                )

            movies = Movie.objects.filter(vote_count__lte=num)
            self.stdout.write(self.style.WARNING(
                f"Найдено {len(movies)} фильмов."
            ))

            confirm = input("Удалить эти фильмы? (y/n): ")

            if confirm == 'y':
                self.stdout.write(self.style.WARNING(
                    'Удаление началось...'
                ))
                movies.delete()
                self.stdout.write(self.style.WARNING(
                    'Удаление успешно'
                ))
            else:
                raise ValueError(
                    'Фильмы не удалены'
                )

        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING(
                "\n⛔  Загрузка остановлена пользователем."
            ))
