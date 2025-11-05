import os
from datetime import datetime, timedelta
import requests
from flask.cli import load_dotenv


def get_mlb_stats_api_response(endpoint, version='v1', params=None, is_full_endpoint=False,
                               verbose=False):
    params = params or {}
    url = os.getenv("API_BASE_URL")
    if not url:
        raise ValueError("API_BASE_URL environment variable is not set.")

    # endpoint contains api/{version}
    if is_full_endpoint:
        url += f'{endpoint}'
    else:
        url += f'/api/{version}{endpoint}'

    try:
        response = requests.get(url, params=params)
        response.raise_for_status()  # If HTTPError, this line raises it
    except requests.exceptions.HTTPError as e:
        if verbose:
            print(f"HTTP Error for {url}: {e}")
        raise Exception(f"HTTP error fetching data from {url}: {e}") from e
    except requests.exceptions.ConnectionError as e:
        if verbose:
            print(f"Connection Error for {url}: {e}")
        raise Exception(f"Connection error fetching data from {url}: {e}") from e
    except requests.exceptions.Timeout as e:
        if verbose:
            print(f"Timeout Error for {url}: {e}")
        raise Exception(f"Timeout error fetching data from {url}: {e}") from e
    except requests.exceptions.RequestException as e:
        # This catches any other requests-related exceptions not specifically handled
        if verbose:
            print(f"Request Error for {url}: {e}")
        raise Exception(f"Generic request error fetching data from {url}: {e}") from e

    return {'endpoint':url, 'params': params, 'response': response, 'response_status_code': response.status_code}


def get_mlb_teams(season=None, verbose=False):
    endpoint = '/teams'
    params = {'sportId': 1}

    if season:
        params['season'] = season

    return get_mlb_stats_api_response(endpoint, params=params, verbose=verbose)


def get_mlb_schedule(start_date:str, end_date:str, verbose:bool = False):
    endpoint = "/schedule/games"

    if not start_date and not end_date:
        # if no date params: default yesterday as start date, today as end date
        start_date_dt = (datetime.now().date() - timedelta(days=1))
        end_date_dt = datetime.now().date()
    elif start_date and end_date:
        # Make sure dates passed to function are valid
        try:
            start_date_dt = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date_dt = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            raise ValueError("improper date format. must be YYYY-MM-DD")
    else:
        #either start or end date was provided but not both
        raise ValueError("start_date and end_date are both required if one or the other is provided")

    if start_date_dt > end_date_dt:
        raise ValueError("startDate must be earlier than endDate.")

    params = {'sportId': 1, 'startDate': start_date_dt.strftime('%Y-%m-%d'), 'endDate': end_date_dt.strftime('%Y-%m-%d')}

    if verbose:
        print(f'GET /schedule/games?startDate={start_date_dt}&endDate={end_date_dt}')

    response = get_mlb_stats_api_response(
        endpoint=endpoint,
        params=params,
        verbose=verbose)

    return response


def get_gamePks(start_date=(datetime.now().date() - timedelta(days=1)).strftime('%Y-%m-%d'), end_date=datetime.now().date().strftime('%Y-%m-%d'),
                            verbose=False) -> list[int]:

    raw_schedule = get_mlb_schedule(start_date=start_date,
                                    end_date=end_date,
                                    verbose=verbose)

    schedule_json = raw_schedule['response'].json()
    schedule_dates = schedule_json.get('dates')
    game_pks = []
    for schedule in schedule_dates:
        scheduled_games = schedule.get('games')
        for game in scheduled_games:
            game_pks.append(game['gamePk'])

    return game_pks


def get_mlb_game_data(start_date=(datetime.now().date() - timedelta(days=1)).strftime('%Y-%m-%d'),
                      end_date=datetime.now().date().strftime('%Y-%m-%d'),
                      verbose=False):

    # get the list of gamePks from /schedule for the time period requested
    game_ids = get_gamePks(start_date=start_date,end_date=end_date,verbose=verbose)

    if not game_ids and verbose:
        print(f'No game data for {start_date} thru {end_date}')

    #fetch /game data
    game_data = []
    for game_id in game_ids:

        endpoint = f'/game/{game_id}/feed/live'
        resp = get_mlb_stats_api_response(endpoint=endpoint,
                                          version='v1.1',
                                          verbose=verbose,
                                          is_full_endpoint=False)

        if resp.status_code == 200 and resp.json()['gameData']:
            game_data.append({'gamePk': resp.json()['gamePk'],
                              'schedule': resp.json()['gameData']['datetime'],
                                  'teams': resp.json()['gameData']['teams'],
                                  'venue': resp.json()['gameData']['venue'],
                                  'weather': resp.json()['gameData']['weather'],
                              'gameInfo': resp.json()['gameData']['gameInfo']})

        elif not resp.json()['gameData'] and verbose:
            print(f'No game data for game {game_id}')

    return game_data


def get_mlb_live_data(start_date=(datetime.now().date() - timedelta(days=1)).strftime('%Y-%m-%d'),
                      end_date=datetime.now().date().strftime('%Y-%m-%d'),
                      verbose=False):

    # get the list of gamePks from /schedule for the time period requested
    game_ids = get_gamePks(start_date=start_date,end_date=end_date,verbose=verbose)
    print(f'found {len(game_ids)} live games!')

    if not game_ids and verbose:
        print(f'No game data for {start_date} thru {end_date}')

    responses=[]
    for game_id in game_ids:
        endpoint = f'/game/{game_id}/feed/live'
        response = get_mlb_stats_api_response(
                                        endpoint=endpoint,
                                        version='v1.1',
                                        verbose=verbose,
                                        is_full_endpoint=False)
        if response['response_status_code'] == 200:
            responses.append(response)

    return responses


def get_mlb_at_bats(start_date=None,
                    end_date=datetime.now().date().strftime('%Y-%m-%d'),
                    season=datetime.now().year,
                    verbose=False):

    # get the games scheduled for time period requested
    schedule = get_mlb_schedule(start_date=start_date,
                                end_date=end_date,
                                verbose=verbose)

    # initialize lists
    game_plays = []
    game_ids = get_gamePks(start_date=start_date,end_date=end_date,verbose=verbose)

    if game_ids:
        print(f'fetching at bats for {len(game_ids)} games')
        for game_id in game_ids:
            endpoint = f'/game/{game_id}/feed/live'
            resp = get_mlb_stats_api_response(endpoint=endpoint,
                                              version='v1.1',
                                              verbose=verbose,
                                              is_full_endpoint=False)

            live_data = resp.json()["liveData"]
            plays =  live_data["plays"]['allPlays']

            #append all plays in a list for each game played
            at_bats = []
            if plays:
                for play in plays:
                    at_bat = {
                            'about': play['about'],
                            'matchup': play['matchup'],
                            'result': play['result'],
                            'runners': play['runners'],
                            'playOutcome': play['playEvents']
                        }
                    at_bats.append(at_bat)
            game_plays.append({'gamePk': resp.json()['gameData']['game']['pk'], 'plays': at_bats})

    else:
        print('no games to process.')

    return game_plays


def get_mlb_players(start_date=(datetime.now().date() - timedelta(days=7)).strftime('%Y-%m-%d'),
                    end_date=datetime.now().date().strftime('%Y-%m-%d'),
                    verbose=True):

    game_ids = get_gamePks(start_date=start_date,end_date=end_date,verbose=verbose)

    players = []
    player_links = []
    persons = []
    if game_ids:
        for game_id in game_ids:
            game_endpoint = f'/game/{game_id}/feed/live'
            resp = get_mlb_stats_api_response(endpoint=game_endpoint,
                                              version='v1.1',
                                              verbose=False)
            roster = [list(resp.json()["liveData"]["boxscore"]["teams"]["away"]["players"].values()),
                      list(resp.json()["liveData"]["boxscore"]["teams"]["home"]["players"].values())]

            for team_players in roster:

                for player in team_players:

                    if 'parentTeamId' not in player:
                        player_dict = {'link': player['person']['link'], 'teamId': 0}
                    else :
                        player_dict = {'link': player['person']['link'], 'teamId': player['parentTeamId']}

                    if player_dict['link'] not in player_links:
                        players.append(player_dict)
                        player_links.append(player_dict['link'])

        print(f'number of active players: {len(players)}')

        for player_data in players:
            resp = get_mlb_stats_api_response(player_data['link'],
                                              is_full_endpoint=True,
                                              verbose=False)
            if resp.status_code == 200:
                person = resp.json()['people'][0]
                person['teamId'] = player_data['teamId']
                persons.append(person)


    return persons
