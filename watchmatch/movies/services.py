import logging
import uuid
import random


from .models import Movie


logger = logging.getLogger(__name__)


def get_movie(movie_id=None) -> Movie:
    """
    Делает обращение к бд,
    получает либо случайный фильм,
    либо конкретный по movie_id.

    Возвращает словарь с данными фильма
    """
    if movie_id:
        try:
            movie = Movie.objects.get(pk=movie_id)
        except Movie.DoesNotExist:
            return None

    else:
        ids = Movie.objects.values_list('id', flat=True)
        if not ids:
            return None
        movie_id = random.choice(ids)
        return Movie.objects.get(pk=movie_id)

    return movie


def get_movies_by_room(room, count=100) -> list[Movie]:
    """
    Возвращает список фильмов из TMDB по фильтрам комнаты.
    - count: сколько фильмов нужно вернуть
    """
    genres = room.genres.all()
    gte = min(room.year_start, room.year_end)
    lte = max(room.year_start, room.year_end)
    countries = room.countries.all()
    adult = room.adult
    vote_average = room.vote_average

    qs = Movie.objects.all()

    qs = qs.filter(genres__in=genres).distinct()

    if countries.exists():
        qs = qs.filter(countries__in=countries).distinct()

    qs = qs.filter(release_date__year__gte=gte, release_date__year__lte=lte)

    if adult == 0:
        qs = qs.filter(vote_average__gte=vote_average, adult=adult)

    qs = list(qs)

    random.shuffle(qs)

    return qs[:count]
