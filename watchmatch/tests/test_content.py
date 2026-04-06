from http import HTTPStatus

import pytest
from django.urls import reverse

from rooms.forms import RoomForm, JoinRoomForm


@pytest.mark.django_db
def test_homepage_template(client, url_homepage_index):
    """Главная страница рендерится с шаблоном core/index.html."""
    response = client.get(url_homepage_index)

    assert response.status_code == HTTPStatus.OK
    assert 'core/index.html' in [t.name for t in response.templates]


@pytest.mark.django_db
def test_create_room_contains_form(auth_user_client):
    """Страница создания комнаты содержит форму RoomForm."""
    url = reverse('rooms:create_room')
    response = auth_user_client.get(url)

    assert 'form' in response.context
    assert isinstance(response.context['form'], RoomForm)


@pytest.mark.django_db
def test_join_room_contains_form(auth_user_client):
    """Страница присоединения к комнате содержит форму JoinRoomForm."""
    url = reverse('rooms:join_room')
    response = auth_user_client.get(url)

    assert 'form' in response.context
    assert isinstance(response.context['form'], JoinRoomForm)


@pytest.mark.django_db
def test_room_detail_contains_participants(auth_user_client, participants, room):
    """Страница комнаты содержит корректных участников."""
    url = reverse('swipes:play_room', args=[room.pk, participants[0].pk])
    response = auth_user_client.get(url)

    assert 'room' in response.context
    assert response.context['room'] == room

    assert room.participants.count() == 2


@pytest.mark.django_db
def test_room_detail_displays_genres(auth_user_client, room, participants):
    """Страница комнаты отображает жанры."""
    url = reverse('swipes:play_room', args=[room.pk, participants[0].pk])
    response = auth_user_client.get(url)

    assert 'room' in response.context
    assert room.genres.exists()


@pytest.mark.django_db
def test_api_movie_detail(auth_user_client_token, movie, url_api_v1_movies_detail):
    """АПИ выдает верные поля по фильму"""
    response = auth_user_client_token.get(url_api_v1_movies_detail)

    assert response.status_code == HTTPStatus.OK

    data = response.json()

    assert data['id'] == movie.id
    assert data['title'] == movie.title
    assert data['original_title'] == movie.original_title
    assert isinstance(data['genres'], list)
    assert data['genres'][0]['name'] == 'Жанр 1'
    assert data['adult'] == movie.adult
    assert float(data['vote_average']) == movie.vote_average
    assert data['overview'] == movie.overview


@pytest.mark.django_db
def test_api_random_movie(auth_user_client_token, url_api_v1_random_movie, movie):
    """АПИ выдает случайный фильм"""
    response = auth_user_client_token.get(url_api_v1_random_movie)

    assert response.status_code == HTTPStatus.OK

    data = response.json()

    assert 'title' in data
    assert 'original_title' in data
    assert 'genres' in data


@pytest.mark.django_db
def test_api_rooms_list(
        auth_user_client_token,
        room,
        room_without_participant,
        participant,
        url_api_v1_list_or_create_rooms
):
    """АПИ выдает список комнат, в которой состоит пользователь"""
    response = auth_user_client_token.get(url_api_v1_list_or_create_rooms)

    assert response.status_code == HTTPStatus.OK

    data = response.json()

    assert len(data) == 1
    assert data[0]['id'] == room.id
    assert data[0]['name'] == room.name
    assert data[0]['count_participants'] == room.count_participants
    assert isinstance(data[0]['genres'], list)
    assert data[0]['genres'][0]['name'] == 'Жанр 1'
    assert data[0]['year_start'] == room.year_start
    assert data[0]['year_end'] == room.year_end
    assert data[0]['adult'] == room.adult
    assert float(data[0]['vote_average']) == room.vote_average
    assert data[0]['is_playing'] == room.is_playing
    assert data[0]['select_movie'] == room.select_movie


@pytest.mark.django_db
def test_api_room_detail(
        auth_user_client_token,
        room,
        participants,
        url_api_v1_detail_room
):
    """АПИ возвращает информацию о комнате"""
    response = auth_user_client_token.get(url_api_v1_detail_room)

    assert response.status_code == HTTPStatus.OK

    data = response.json()

    assert data['id'] == room.id
    assert data['name'] == room.name
    assert data['count_participants'] == room.count_participants
    assert isinstance(data['genres'], list)
    assert data['genres'][0]['name'] == 'Жанр 1'
    assert data['year_start'] == room.year_start
    assert data['year_end'] == room.year_end
    assert data['adult'] == room.adult
    assert float(data['vote_average']) == room.vote_average
    assert data['is_playing'] == room.is_playing
    assert data['select_movie'] == room.select_movie

    assert len(data['participants']) == 2
    assert len(data['participants']) == room.count_participants
    assert participants[0].name.username in data['participants']
