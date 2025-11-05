import datetime
from sqlalchemy import create_engine, text, exc
from sqlalchemy.dialects.postgresql import insert
from typing import Literal
import pandas as pd
from dotenv import load_dotenv
import os
from etl import models

load_dotenv()


def get_db_credentials():
    return {
        'user': os.getenv("DB_USER"),
        'password': os.getenv("DB_PASSWORD"),
        'host':  os.getenv("DB_HOST"),
        'port': os.getenv("DB_PORT"),
        'db': os.getenv("DB_NAME")
    }


def connect_db():
    creds = get_db_credentials()
    user = creds['user']
    password = creds['password']
    host = creds['host']
    port = creds['port']
    db = creds['db']

    try:
        engine = create_engine(f'postgresql://{user}:{password}@{host}:{port}/{db}')
        return engine
    except Exception as e:
        print(e)


def truncate_table(table_name: str, db_schema: str):
    try:
        conn = connect_db()

        with conn.connect() as connection:
            statement = connection.execute(text(f"TRUNCATE TABLE {db_schema}.{table_name} RESTART IDENTITY CASCADE;"))
            statement.connection.commit()
        return f"Table {db_schema}.{table_name} truncated successfully."

    except Exception as e:
        return f"Error truncating table: {e}"


#Generic function to write data with a known schema into the db
def write_to_db(data,
                data_schema:    dict=None,
                db_schema:      str='raw',
                table_name:     str=None,
                write_mode:     Literal['fail', 'append', 'replace', 'reload']='replace',
                verbose:        bool=False):

    if write_mode not in ['append', 'replace', 'fail', 'reload']:
        raise ValueError('write_mode must be one of "append", "replace", "fail", "reload"')

    if not data_schema:
        raise ValueError('data_schema must be provided')

    if not table_name:
        raise ValueError('table_name must be provided')

    df = pd.DataFrame(data)
    row_count = len(df)
    conn = connect_db()
    try:

        #do not want the table dropped, only truncated
        if write_mode == Literal['reload']:
            truncate_table(table_name, db_schema)
            write_mode = 'append'

        rows_affected = df.to_sql(name=table_name,
                  schema=db_schema,
                  con=conn,
                  if_exists=write_mode,
                  dtype=data_schema,
                  index=False)

        if verbose:
            print(f"Rows affected: {rows_affected}\n Row count: {row_count}")

        return rows_affected

    except Exception as e:
        print(f"Error writing to table: {e}")
        return  0


#insert api Response objects to the mlb_raw.apiResponse Table
def add_api_response_to_db(topic:str, endpoint: str, response: dict, params:dict = None) -> dict:
    try:
        sql_insert_stmt = insert(models.RawAPIResponse).values(topic=topic, endpoint=endpoint, params=params, response=response)
        sql_update_stmt = sql_insert_stmt.on_conflict_do_update(
            index_elements=[models.RawAPIResponse.topic, models.RawAPIResponse.endpoint, models.RawAPIResponse.params],
            set_=dict(
                    response=sql_insert_stmt.excluded.response,
                    is_processed=False,
                    ingestion_timestamp=datetime.datetime.now(),
            ),
        )
        result = models.db.session.execute(sql_update_stmt)
        row_count = result.rowcount
        models.db.session.commit()
        return {'status': 'success', 'message': f"API response loaded successfully: {row_count}"}
    # db errors
    except exc.NoSuchTableError as e:
        models.db.session.rollback()
        return {'status': 'Fail', 'message': f'Table not found: {e}'}

    except exc.NoSuchColumnError as e:
        models.db.session.rollback()
        return {'status': 'Fail', 'message': f'Column not found: {e}'}

    except exc.DBAPIError as e:
        models.db.session.rollback()
        return {'status': 'Fail', 'message': f'Database error: {e}'}

    except exc.SQLAlchemyError as e:
        models.db.session.rollback()
        return {'status': 'Fail', 'message': f'SQLAlchemy error: {e}'}

    except Exception as e:
        models.db.session.rollback()
        return {'status': 'Fail', 'message': str(e)}


def extract_raw_api_data(topic:str, endpoint:str = None, is_processed:bool=False, _id:int=None) -> dict:
    results = []

    if topic is None: #this value is required
        raise ValueError("topic not provided")
    elif topic in ['mlb_teams', 'mlb_schedules', 'mlb_live_games'] or _id is not None: #prevents unexpected queries
        try:
            if _id:
                data = models.RawAPIResponse(topic=topic,endpoint=endpoint,params={'id':_id})
            else:
                data = models.db.session.query(models.RawAPIResponse).filter_by(topic=topic, is_processed=is_processed).all()
            for record in data:
                results.append(record.to_dict())
        except Exception as e:
            raise Exception(f"Error extracting raw data: {e}")
    else:
        raise ValueError(f"Invalid topic params: {topic}")
    return {'results': results, 'status': 'success'}


def transform_raw_team_data(raw_team_data: dict) -> dict[str, list]:
    transformed_results = []
    untransformed_results = []
    raw_teams = raw_team_data.get('teams')
    if not raw_teams:
        untransformed_results.append({
                'source': 'RawAPIResponse',
                'endpoint': 'teams',
                'response': raw_team_data,
                'status': 'error',
                'message': f"unexpected format, 'teams' key not found: {e}"
        })
    row_id = 0
    for raw_team in raw_teams:
        try:
            row_id += 1
            transformed_team = {
                                'id': raw_team['id'],
                                'teamURL': raw_team['link'],
                                'teamName': raw_team['name'],
                                'teamAbbreviation': raw_team['abbreviation'],
                                'teamLocation': raw_team['locationName'],
                                'sportId': raw_team['sport']['id'],
                                'sportName': raw_team['sport']['name'],
                                'sportURL': raw_team['sport']['link'],
                                'venueID': raw_team['venue']['id'],
                                'venueName': raw_team['venue']['name'],
                                'venueURL': raw_team['venue']['link'],
                                'isActive': raw_team['active'],
                                'leagueID': raw_team['league']['id'],
                                'leagueName': raw_team['league']['name'],
                                'leagueURL': raw_team['league']['link'],
                                'season': raw_team['season'],
                                'clubName': raw_team['clubName'],
                                'divisionID': raw_team['division']['id'],
                                'divisionName': raw_team['division']['name'],
                                'divisionURL': raw_team['division']['link'],
                                'fileCode': raw_team.get('fileCode'),
                                'teamCode': raw_team['teamCode'],
                                'shortName': raw_team['shortName'],
                                'springVenueID': raw_team['springVenue']['id'],
                                'springVenueURL': raw_team['springVenue']['link'],
                                'springLeagueID': raw_team['springLeague']['id'],
                                'springLeagueName': raw_team['springLeague']['name'],
                                'springLeagueAbbreviation': raw_team['springLeague']['abbreviation'],
                                'springLeagueURL': raw_team['springLeague']['link'],
                                'allStarStatus': raw_team['allStarStatus'],
                                'franchiseName': raw_team['franchiseName'],
                                'firstYearOfPlay': raw_team['firstYearOfPlay']
            }
            transformed_results.append(transformed_team)
        except KeyError as e:
                untransformed_results.append({
                    'source': 'rawAPIResponse',
                    'endpoint': 'teams',
                    'id': raw_team['id'],
                    'response_row_id': row_id,
                    'status': 'failed',
                    'message': f"Missing expected key: {e}"
                })
    return {'status':'success', 'transformedResults':transformed_results, 'untransformedResults':untransformed_results}


def transform_raw_schedule_data(raw_schedule_data: dict) -> dict:
    transformed_results = []
    untransformed_results = []
    try:
        schedule_dates = raw_schedule_data.get('dates')
        for schedule in schedule_dates:
            schedule_date = schedule['date']
            scheduled_games = schedule.get('games')
            row_id=0
            for game in scheduled_games:
                row_id += 1
                try:
                    transformed_record = {
                        'game_date': schedule_date,
                        'game_link': game['link'],
                        'is_tie': game.get('isTie'),
                        'is_double_header': game.get('isDoubleheader'),
                        'away_team_id': game['teams']['away']['team']['id'],
                        'away_team_score': game.get('teams',{}).get('away',{}).get('score'),
                        'away_team_is_winner': game.get('teams',{}).get('away',{}).get('isWinner'),
                        'away_team_is_split_squad': game['teams']['away']['splitSquad'],
                        'away_team_win_pct': game['teams']['away']['leagueRecord']['pct'],
                        'away_team_wins': game['teams']['away']['leagueRecord']['wins'],
                        'away_team_losses': game['teams']['away']['leagueRecord']['losses'],
                        'away_team_series_number': game['teams']['away']['seriesNumber'],
                        'home_team_id': game['teams']['home']['team']['id'],
                        'home_team_score': game.get('teams',{}).get('home',{}).get('score'),
                        'home_team_is_winner': game.get('teams',{}).get('home',{}).get('isWinner'),
                        'home_team_is_split_squad': game['teams']['home']['splitSquad'],
                        'home_team_win_pct': game['teams']['away']['leagueRecord']['pct'],
                        'home_team_wins': game['teams']['home']['leagueRecord']['wins'],
                        'home_team_losses': game['teams']['home']['leagueRecord']['losses'],
                        'home_team_series_number': game['teams']['away']['seriesNumber'],
                        'venue_id': game['venue']['id'],
                        'game_pk': game['gamePk'],
                        'season': game['season'],
                        'status_code':game['status']['statusCode'],
                        'status_code_description':game['status']['detailedState'],
                        'game_date_time': game['gameDate'],
                        'game_type': game['gameType'],
                        'official_date': game.get('officialDate'),
                        'games_in_series': game['gamesInSeries'],
                        'series_game_number': game['seriesGameNumber'],
                        'series_description': game['seriesDescription']
                    }
                    transformed_results.append(transformed_record)
                except KeyError as e:
                    untransformed_results.append({
                        'game_date': schedule_date,
                        'row_id': row_id,
                        'error': f"Missing expected key: {e}"
                    })
    except Exception as e:
            untransformed_results.append({
                'source': 'rawAPIResponse',
                'endpoint': 'teams',
                'status': 'failed',
                'message': f"error processing raw schedule data: {e}"
            })

    return {'status':'success', 'transformedResults':transformed_results, 'untransformedResults':untransformed_results}


def transform_raw_players(game_feed: dict) -> dict:
    transformed_results = []
    untransformed_results = []
    players = game_feed.get("gameData").get("players")#this should return a dictionary of dicts
    for player_id, player_attributes in players.items():
        try:
            transformed_results.append({
                'player_id': player_attributes['id'],
                'player_url': player_attributes['link'],
                'is_active': player_attributes.get('active'),
                'is_player': player_attributes.get('isPlayer'),
                'birth_date': player_attributes.get('birthDate'),
                'birth_city': player_attributes.get('birthCity'),
                'birth_state_province': player_attributes.get('birthStateProvince'),
                'birth_country': player_attributes.get('birthCountry'),
                'current_age': player_attributes.get('currentAge'),
                'draft_year': player_attributes.get('draftYear'),
                'gender': player_attributes.get('gender'),
                'height': player_attributes.get('height'),
                'weight': player_attributes.get('weight'),
                'bat_side_code': player_attributes.get('batSide').get('code'),
                'bat_side_description': player_attributes.get('batSide').get('description'),
                'full_name': player_attributes.get('fullName'),
                'last_name': player_attributes.get('lastName'),
                'middle_name': player_attributes.get('middleName'),
                'first_name': player_attributes.get('firstName'),
                'nickname': player_attributes.get('nickName'),
                'pronunciation': player_attributes.get('pronunciation'),
                'pitch_hand_code': player_attributes.get('pitchHand').get('code'),
                'pitch_hand_description': player_attributes.get('pitchHand').get('description'),
                'primary_position_code': player_attributes.get('primaryPosition').get('code'),
                'primary_position_name': player_attributes.get('primaryPosition').get('name'),
                'primary_position_type': player_attributes.get('primaryPosition').get('type'),
                'primary_position_abbreviation': player_attributes.get('primaryPosition').get('abbreviation'),
                'strike_zone_top': player_attributes.get('strikeZoneTop'),
                'strike_zone_bottom': player_attributes.get('strikeZoneBottom')
            })
        except KeyError as e:
            print(f'KeyError: {e}')
            untransformed_results.append(player_id)
        except AttributeError as e:
            print(f'AttributeError: {e}')
            untransformed_results.append(player_id)
    return {'status': 'success', 'transformedResults': transformed_results,
            'untransformedResults': untransformed_results}

def transform_raw_play_events(game_feed:dict):
    transformed_results = []
    untransformed_results = []
    all_plays = game_feed.get('liveData').get('plays').get('allPlays')
    game_pk = game_feed.get('gamePk')
    for play in all_plays:
        try:
            play_events = play.get('playEvents')
            for event in play_events:
                transformed_record = {
                        'game_pk': game_pk, #required
                        'at_bat_index':  play['atBatIndex'], #required field
                        'at_bat_play_event_index': event['index'], #required field
                        'play_id': event.get('playId'),
                        'at_bat_pitch_number': event.get('pitchNumber'),
                        'inning': play['about']['inning'],
                        'half_inning': play['about']['halfInning'],
                        'is_top_inning': play.get('about').get('isTopInning'),
                        'batter_id': play.get('matchup').get('batter').get('id'),
                        'pitcher_id': play.get('matchup').get('pitcher').get('id'),
                        'at_bat_start_time': play.get('about').get('startTime'),
                        'at_bat_end_time': play.get('about').get('endTime'),
                        'at_bat_is_complete': play.get('about').get('isComplete'),
                        'at_bat_is_scoring_play': play.get('about').get('isScoringPlay'),
                        'at_bat_has_out': play.get('about').get('hasOut'),
                        'at_bat_has_review': play.get('about').get('hasReview'),
                        'result_type': play.get('result').get('type'),
                        'result_event_type': play.get('result').get('eventType'),
                        'result_event': play.get('result').get('event'),
                        'result_event_description': play.get('result').get('description'),
                        'result_event_is_out': play.get('result').get('isOut'),
                        'play_event_type': event.get('type'),
                        'play_call_code': event.get('details',{}).get('call',{}).get('code'),
                        'play_call_description': event.get('details',{}).get('call',{}).get('description'),
                        'pitch_type_code': event.get('details', {}).get('type',{}).get('code'),
                        'pitch_type_description': event.get('details').get('type',{}).get('description'),
                        'play_event_is_out': event.get('details',{}).get('isOut'),
                        'play_event_is_ball': event.get('details', {}).get('isBall'),
                        'play_event_is_strike': event.get('details', {}).get('isStrike'),
                        'play_event_is_in_play': event.get('details', {}).get('isInPlay'),
                        'play_event_description': event.get('details',{}).get('description'),
                        'play_start_time': event.get('startTime'),
                        'play_end_time': event.get('endTime'),
                        'pitch_zone': event.get('pitchData',{}).get('zone'),
                        'pitch_break_spin_rate': event.get('pitchData',{}).get('breaks',{}).get('spinRate'),
                        'pitch_break_angle': event.get('pitchData',{}).get('breaks',{}).get('breakAngle'),
                        'pitch_break_vertical': event.get('pitchData',{}).get('breaks',{}).get('breakVertical'),
                        'pitch_break_horizontal': event.get('pitchData',{}).get('breaks',{}).get('breakHorizontal'),
                        'pitch_break_vertical_induced': event.get('pitchData',{}).get('breaks',{}).get('breakVerticalInduced'),
                        'pitch_break_spin_direction': event.get('pitchData',{}).get('breaks',{}).get('spinDirection'),
                        'pitch_start_speed': event.get('pitchData',{}).get('startSpeed'),
                        'pitch_end_speed': event.get('pitchData',{}).get('endSpeed'),
                        'pitch_extension': event.get('pitchData',{}).get('extension'),
                        'pitch_plate_time': event.get('pitchData',{}).get('plateTime'),
                        'pitch_strike_zone_top': event.get('pitchData',{}).get('strikeZoneTop'),
                        'pitch_strike_zone_bottom': event.get('pitchData',{}).get('strikeZoneBottom'),
                        'pitch_coordinates': event.get('pitchData',{}).get('coordinates'),
                        'hit_hardness': event.get('hitData',{}).get('hardness'),
                        'hit_location': event.get('hitData',{}).get('location'),
                        'hit_trajectory': event.get('hitData',{}).get('trajectory'),
                        'hit_coordinates': event.get('hitData',{}).get('coordinates'),
                        'hit_launch_angle': event.get('hitData',{}).get('launchAngle'),
                        'hit_launch_speed': event.get('hitData',{}).get('launchSpeed'),
                        'hit_total_distance': event.get('hitData',{}).get('totalDistance'),
                        'runners': play.get('runners'),
                        'result_rbi': play.get('result').get('rbi'),
                        'result_away_score': play.get('result').get('awayScore'),
                        'result_home_score': play.get('result').get('homeScore'),
                }
                transformed_results.append(transformed_record)

        except KeyError as e:
            print(f'KeyError: {e}')
            untransformed_results.append(play)
        except AttributeError as e:
            print(f'AttributeError: {e}')
            untransformed_results.append(play)
    return {'status': 'success', 'transformedResults':transformed_results,  'untransformedResults': untransformed_results}

def transform_raw_runner_movements(game_feed:dict):
    transformed_results = []
    untransformed_results = []
    plays = game_feed.get('liveData').get('plays').get('allPlays')
    game_pk = game_feed.get('gamePk')
    runners_seen = set()
    for play in plays:
        try:
            #make sure duplicate objects are not captured
            runners = play.get('runners')
            at_bat_index = play['about']['atBatIndex']
            for runner in runners:
                responsible_pitcher_id = runner.get('details', {}).get('responsiblePitcher')
                responsible_pitcher_id = responsible_pitcher_id.get('id') if isinstance(responsible_pitcher_id,
                                                                                        dict) else None
                transformed_record = {
                    'game_pk': game_pk,
                    'at_bat_index': at_bat_index,
                    'runner_id': runner.get('details',{}).get('runner',{}).get('id'),
                    'play_index': runner.get('details', {}).get('playIndex'),
                    'is_rbi': runner.get('details',{}).get('rbi'),
                    'event_name': runner.get('details',{}).get('event'),
                    'is_earned': runner.get('details',{}).get('earned'),
                    'event_type': runner.get('details',{}).get('eventType'),
                    'is_team_unearned': runner.get('details',{}).get('teamUnearned'),
                    'is_scoring_event': runner.get('details',{}).get('isScoringEvent'),
                    'movement_reason': runner.get('details',{}).get('movementReason'),
                    'responsible_pitcher': (runner.get('details', {}).get('responsiblePitcher') or {}).get('id'), #returns None or a dictionary containing id
                    'movement_start_base': runner.get('movement',{}).get('start'),
                    'movement_end_base': runner.get('movement',{}).get('end'),
                    'movement_origin_base': runner.get('movement',{}).get('originBase'),
                    'movement_out_base': runner.get('movement',{}).get('outBase'),
                    'movement_out_number': runner.get('movement',{}).get('outNumber'),
                    'is_out': runner.get('movement',{}).get('isOut')
                }
                transformed_record_tuple = tuple(sorted(transformed_record.items()))
                if transformed_record_tuple not in runners_seen:
                    runners_seen.add(transformed_record_tuple)
                    transformed_results.append(transformed_record)
        except KeyError as e:
                print(f'KeyError: {e}')
        except AttributeError as e:
                print(f'AttributeError: {e}')

    return {'status': 'success', 'transformedResults': transformed_results, 'untransformedResults': untransformed_results}

def add_curated_teams_to_db(data: list[dict]) -> None:
    try:
        for record in data:
            new_curated_team = models.CuratedTeam(
                id=record['id'],
                team_url=record['teamURL'],
                team_name=record['teamName'],
                team_abbreviation=record['teamAbbreviation'],
                team_location=record['teamLocation'],
                sport_id=record['sportId'],
                sport_name=record['sportName'],
                sport_url=record['sportURL'],
                venue_id=record['venueID'],
                venue_name=record['venueName'],
                venue_url=record['venueURL'],
                is_active=record['isActive'],
                league_id=record['leagueID'],
                league_name=record['leagueName'],
                league_url=record['leagueURL'],
                season=record['season'],
                club_name=record['clubName'],
                division_id=record['divisionID'],
                division_name=record['divisionName'],
                division_url=record['divisionURL'],
                file_code=record['fileCode'],
                team_code=record['teamCode'],
                short_name=record['shortName'],
                spring_venue_id=record['springVenueID'],
                spring_venue_url=record['springVenueURL'],
                spring_league_id=record['springLeagueID'],
                spring_league_name=record['springLeagueName'],
                spring_league_abbreviation=record['springLeagueAbbreviation'],
                spring_league_url=record['springLeagueURL'],
                all_star_status=record['allStarStatus'],
                franchise_name=record['franchiseName'],
                first_year_of_play=record['firstYearOfPlay'],
                created_at=datetime.datetime.now(),
                updated_at=datetime.datetime.now()
            )
            models.db.session.merge(new_curated_team)
        models.db.session.commit()

    except Exception as e:
        raise Exception(f"Error adding curated team data: {e}")


def add_curated_schedule_to_db(data: list[dict]) -> int:
    if len(data) > 0:
        try:
            sql_insert_stmt = insert(models.CuratedSchedule).values(data)
            sql_update_stmt = sql_insert_stmt.on_conflict_do_nothing()
            '''
                (
                index_elements=[models.CuratedSchedule.game_pk],
                set_=dict(
                    game_date=sql_insert_stmt.excluded.game_date,
                    game_link=sql_insert_stmt.excluded.game_link,
                    is_tie=sql_insert_stmt.excluded.is_tie,
                    is_double_header=sql_insert_stmt.excluded.is_double_header,
                    away_team_id=sql_insert_stmt.excluded.away_team_id,
                    away_team_score=sql_insert_stmt.excluded.away_team_score,
                    away_team_is_winner=sql_insert_stmt.excluded.away_team_is_winner,
                    away_team_is_split_squad=sql_insert_stmt.excluded.away_team_is_split_squad,
                    away_team_wins=sql_insert_stmt.excluded.away_team_wins,
                    away_team_losses=sql_insert_stmt.excluded.away_team_losses,
                    away_team_win_pct=sql_insert_stmt.excluded.away_team_win_pct,
                    away_team_series_number=sql_insert_stmt.excluded.away_team_series_number,
                    home_team_id=sql_insert_stmt.excluded.home_team_id,
                    home_team_score=sql_insert_stmt.excluded.home_team_score,
                    home_team_is_winner=sql_insert_stmt.excluded.home_team_is_winner,
                    home_team_is_split_squad=sql_insert_stmt.excluded.home_team_is_split_squad,
                    home_team_wins=sql_insert_stmt.excluded.home_team_wins,
                    home_team_losses=sql_insert_stmt.excluded.home_team_losses,
                    home_team_win_pct=sql_insert_stmt.excluded.home_team_win_pct,
                    home_team_series_number=sql_insert_stmt.excluded.home_team_series_number,
                    venue_id=sql_insert_stmt.excluded.venue_id,
                    season=sql_insert_stmt.excluded.season,
                    status_code=sql_insert_stmt.excluded.status_code,
                    game_date_time=sql_insert_stmt.excluded.game_date_time,
                    game_type=sql_insert_stmt.excluded.game_type,
                    official_date=sql_insert_stmt.excluded.official_date,
                    games_in_series=sql_insert_stmt.excluded.games_in_series,
                    series_game_number=sql_insert_stmt.excluded.series_game_number,
                    series_description=sql_insert_stmt.excluded.series_description,
                    _updated_at_timestamp=datetime.datetime.now()
                )'''
            models.db.session.execute(sql_update_stmt)
            models.db.session.commit()
            return 1
        except Exception as e:
            print(f"Error adding curated schedule data: {e}")
            return 0
    else:
        print("No data to add")
        return 1

def add_curated_players_to_db(data: list[dict]) -> int:
    if len(data) > 0:
        try:
            sql_insert_stmt = insert(models.CuratedPlayer).values(data)
            sql_update_stmt = sql_insert_stmt.on_conflict_do_update(
                index_elements=[models.CuratedPlayer.player_id],
                set_=dict(
                    height=sql_insert_stmt.excluded.height,
                    weight=sql_insert_stmt.excluded.weight,
                    full_name=sql_insert_stmt.excluded.full_name,
                    last_name=sql_insert_stmt.excluded.last_name,
                    middle_name=sql_insert_stmt.excluded.middle_name,
                    first_name=sql_insert_stmt.excluded.first_name,
                    nickname=sql_insert_stmt.excluded.nickname,
                    pronunciation=sql_insert_stmt.excluded.pronunciation,
                    birth_country=sql_insert_stmt.excluded.birth_country,
                    birth_city=sql_insert_stmt.excluded.birth_city,
                    birth_state_province=sql_insert_stmt.excluded.birth_state_province,
                    current_age=sql_insert_stmt.excluded.current_age,
                    mlb_debut_date=sql_insert_stmt.excluded.mlb_debut_date,
                    bat_side_code=sql_insert_stmt.excluded.bat_side_code,
                    bat_side_description=sql_insert_stmt.excluded.bat_side_description,
                    _updated_at_timestamp=datetime.datetime.now()
                )
            )
            models.db.session.execute(sql_update_stmt)
            models.db.session.commit()
            return 1
        except Exception as e:
            print(f"Error adding curated schedule data: {e}")
            return 0
    else:
        print("No data to add")
        return 1

def add_curated_play_event_to_db(data: list[dict]) -> int:
    try:
        #do not load any empty lists as this will auto-generate null values in columns ( and will violate non-null constraints)
        if len(data) > 0:
            sql_insert_stmt = insert(models.CuratedPlayEvent).values(data)
            sql_update_stmt = sql_insert_stmt.on_conflict_do_update(
                index_elements=[models.CuratedPlayEvent.game_pk, models.CuratedPlayEvent.at_bat_index, models.CuratedPlayEvent.at_bat_play_event_index],
                set_=dict(at_bat_pitch_number=sql_insert_stmt.excluded.at_bat_pitch_number,
                          play_id=sql_insert_stmt.excluded.play_id,
                          pitcher_id=sql_insert_stmt.excluded.pitcher_id,
                          batter_id=sql_insert_stmt.excluded.batter_id,
                          inning=sql_insert_stmt.excluded.inning,
                          half_inning=sql_insert_stmt.excluded.half_inning,
                          is_top_inning=sql_insert_stmt.excluded.is_top_inning,
                          at_bat_start_time=sql_insert_stmt.excluded.at_bat_start_time,
                          at_bat_end_time=sql_insert_stmt.excluded.at_bat_end_time,
                          at_bat_is_complete=sql_insert_stmt.excluded.at_bat_is_complete,
                          at_bat_is_scoring_play=sql_insert_stmt.excluded.at_bat_is_scoring_play,
                          at_bat_has_out=sql_insert_stmt.excluded.at_bat_has_out,
                          at_bat_has_review=sql_insert_stmt.excluded.at_bat_has_review,
                          result_type=sql_insert_stmt.excluded.result_type,
                          result_event_type=sql_insert_stmt.excluded.result_event_type,
                          result_event_description=sql_insert_stmt.excluded.result_event_description,
                          result_event_is_out=sql_insert_stmt.excluded.result_event_is_out,
                          play_start_time=sql_insert_stmt.excluded.play_start_time,
                          play_end_time=sql_insert_stmt.excluded.play_end_time,
                          play_event_is_out=sql_insert_stmt.excluded.play_event_is_out,
                          play_event_is_in_play=sql_insert_stmt.excluded.play_event_is_in_play,
                          play_event_is_ball=sql_insert_stmt.excluded.play_event_is_ball,
                          play_event_is_strike=sql_insert_stmt.excluded.play_event_is_strike,
                          play_event_description=sql_insert_stmt.excluded.play_event_description,
                          pitch_zone=sql_insert_stmt.excluded.pitch_zone,
                          pitch_break_spin_rate=sql_insert_stmt.excluded.pitch_break_spin_rate,
                          pitch_break_angle=sql_insert_stmt.excluded.pitch_break_angle,
                          pitch_break_vertical=sql_insert_stmt.excluded.pitch_break_vertical,
                          pitch_break_horizontal=sql_insert_stmt.excluded.pitch_break_horizontal,
                          pitch_break_vertical_induced=sql_insert_stmt.excluded.pitch_break_vertical_induced,
                          pitch_break_spin_direction=sql_insert_stmt.excluded.pitch_break_spin_direction,
                          pitch_start_speed=sql_insert_stmt.excluded.pitch_start_speed,
                          pitch_end_speed=sql_insert_stmt.excluded.pitch_end_speed,
                          pitch_extension=sql_insert_stmt.excluded.pitch_extension,
                          pitch_plate_time=sql_insert_stmt.excluded.pitch_plate_time,
                          pitch_strike_zone_top=sql_insert_stmt.excluded.pitch_strike_zone_top,
                          pitch_strike_zone_bottom=sql_insert_stmt.excluded.pitch_strike_zone_bottom,
                          hit_hardness=sql_insert_stmt.excluded.hit_hardness,
                          hit_location=sql_insert_stmt.excluded.hit_location,
                          hit_trajectory=sql_insert_stmt.excluded.hit_trajectory,
                          hit_coordinates=sql_insert_stmt.excluded.hit_coordinates,
                          hit_launch_angle=sql_insert_stmt.excluded.hit_launch_angle,
                          hit_launch_speed=sql_insert_stmt.excluded.hit_launch_speed,
                          hit_total_distance=sql_insert_stmt.excluded.hit_total_distance,
                          runners = sql_insert_stmt.excluded.runners,
                          _updated_at_timestamp=datetime.datetime.now(),
                          ),

                )
            models.db.session.execute(sql_update_stmt)
            models.db.session.commit()
        else:
            print(f'No data to process.')
        return 1
    except Exception as e:
        print(f"Error adding curated Play Event data: {e}")
        return 0

def add_curated_runner_movements_to_db(data: list[dict]) -> int:
    try:
        if len(data) > 0:
            sql_insert_stmt = insert(models.CuratedRunnerMovement).values(data)
            sql_update_stmt = sql_insert_stmt.on_conflict_do_nothing()
            models.db.session.execute(sql_update_stmt)
            models.db.session.commit()
            return 1
        else:
            print(f'no data to process.')
            return 1
    except Exception as e:
        print(f"Error adding curated Runner Movement data: {e}")
        return 0
