import logging

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .services import get_movie


logger = logging.getLogger(__name__)


@login_required
def detail_movie(request, movie_id):
    """Страница конкретного фильма"""
    movie = get_movie(movie_id)

    if movie is None:
        logger.warning(f'Movie not found, movie_id: {movie_id}')
        return render(request, "movies/movie_not_found.html", status=404)

    return render(request, 'movies/detail_movie.html', {'movie': movie})


@login_required
def list_movies(request):
    """Страница случайного фильма"""
    movie = get_movie()

    return render(request, 'movies/list_movies.html', {"movie": movie})
