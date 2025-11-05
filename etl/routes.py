import logging
import etl.api as api_tools, etl.models as models, etl.db as db_lib
import json
from datetime import datetime
from flask import Blueprint, request, jsonify
from etl.ai import get_mlb_plays

logger = logging.getLogger(__name__)
etl_routes = Blueprint('etl_routes', __name__, url_prefix='/etl')

@etl_routes.route('/load_raw_mlb_data', methods=['POST'])
def ingest_raw_mlb_data():
    logger.info('Executing the load_raw_mlb_data workflow.')

    response = []
    payload = request.get_json(force=True)
    start_date = payload.get('startDate', datetime.now().strftime('%Y-%m-%d'))
    end_date = payload.get('end_date', datetime.now().strftime('%Y-%m-%d'))
    execute_teams_pipelines = payload.get('getTeams', False)
    execute_schedules_pipelines = payload.get('getSchedules', False)
    execute_live_data_pipelines = payload.get('getPlays', False)

    logger.info('Pipeline Payload: {}'.format(payload))

    # GET /teams API response and load into APIResponse Table
    if execute_teams_pipelines:
        logger.info('Running the fetch mlb teams pipeline.')
        try:
            mlb_teams_response = api_tools.get_mlb_teams()
            db_response = db_lib.add_api_response_to_db(topic='mlb_teams',
                                          endpoint=mlb_teams_response['endpoint'].json(),
                                          params = mlb_teams_response['params'].json(),
                                          response= mlb_teams_response['response'].json()
                                          )
            response.append({'pipeline': 'ingest_api_teams', 'status': db_response['status'],
                             'message': db_response['message']})
            logger.info('Pipeline Succeeded.')
        except json.decoder.JSONDecodeError:
            response.append({'pipeline': 'ingest_api_teams', 'status': 'Fail',
                             'message': 'malformed json response from mlb teams API'})
            logger.error('malformed json response from mlb teams API')
        except Exception as e:
            response.append({'pipeline': 'ingest_api_teams', 'status': 'Fail',
                             'message':  e})
            logger.error(f'pipeline failed: {e}')
    else:
        logger.debug('Skipping mlb team data as requested.')

    if execute_schedules_pipelines:
        logger.info(f'Executing the fetch mlb schedules pipeline.')
        mlb_schedule_response = api_tools.get_mlb_schedule(start_date=start_date, end_date=end_date)
        db_lib.add_api_response_to_db(topic='mlb_schedules',
                                      endpoint= mlb_schedule_response['endpoint'],
                                      params=mlb_schedule_response['params'],
                                      response= mlb_schedule_response['response'].json())
        response.append({'pipeline': 'ingest_api_schedules_data',
                         'status': 'Success',
                         'message': 'Schedule data fetched and loaded into db successfully.'
                         })
        logger.info('Schedule data fetched and loaded into db successfully.')
    else:
        logger.debug('Skipping MLB schedule data.')

    if execute_live_data_pipelines:
        logger.info(f'Executing the fetch mlb plays pipeline.')
        response = []
        mlb_live_data_responses = api_tools.get_mlb_live_data(start_date=start_date, end_date=end_date)
        for mlb_live_data_response in mlb_live_data_responses:
            db_lib.add_api_response_to_db(topic='mlb_live_games',
                                          endpoint=mlb_live_data_response['endpoint'],
                                          response=mlb_live_data_response['response'].json())
        response.append({'pipeline': 'ingest_mlb_api_live_data',
                         'status': 'Success',
                         'message': 'live game data fetched and loaded into db successfully.'})
        logger.info(f'Live Play Data fetched and loaded into db successfully.')

    return jsonify({'status': 'success', 'response': response})


@etl_routes.route('/load_curated_mlb_data', methods=['POST'])
def load_curated_mlb_data():
    response = {'status': 'success', 'pipelines_executed':[]}
    payload = request.get_json()
    curate_teams = payload.get('getTeams', False)
    curate_schedules = payload.get('getSchedules', False)
    curate_game_feeds = payload.get('getLiveData', True)

    if curate_teams:
        api_teams_response = db_lib.extract_raw_api_data(topic='mlb_teams')
        raw_teams_db_records = api_teams_response.get('results')
        for record in raw_teams_db_records:
            teams = record.get('response')
            teams_transformed_results = db_lib.transform_raw_team_data(teams)
            db_lib.add_curated_teams_to_db(teams_transformed_results['transformedResults'])
        response['pipelines_executed'].append({'pipeline': 'ingest_curated_mlb_teams', 'status': 'Success'})

    if curate_schedules:
        api_schedule_response = db_lib.extract_raw_api_data(topic='mlb_schedules')
        schedules_db_records = api_schedule_response.get('results')
        for record in schedules_db_records:
                schedules = record.get('response')
                schedules_transformed_results = db_lib.transform_raw_schedule_data(schedules)
                db_lib.add_curated_schedule_to_db(schedules_transformed_results['transformedResults'])
        response['pipelines_executed'].append({'pipeline': 'ingest_curated_mlb_schedules', 'status': 'Success'})

    if curate_game_feeds:
        api_game_feeds_response = db_lib.extract_raw_api_data(topic='mlb_live_games', is_processed=False)
        game_feeds_results= api_game_feeds_response.get('results')
        for record in game_feeds_results:
            game_feed = record.get('response')

            runner_movements_transformed_results = db_lib.transform_raw_runner_movements(game_feed)
            player_transformed_results = db_lib.transform_raw_players(game_feed)
            play_events_transformed_results = db_lib.transform_raw_play_events(game_feed)

            db_lib.add_curated_players_to_db(player_transformed_results['transformedResults'])
            response['pipelines_executed'].append({'pipeline': 'ingest_curated_mlb_players', 'status': 'Success'})

            is_curated = db_lib.add_curated_play_event_to_db(play_events_transformed_results['transformedResults'])
            db_lib.add_curated_runner_movements_to_db(runner_movements_transformed_results['transformedResults'])
            if is_curated == 1:
                row_to_update = models.db.session.get(models.RawAPIResponse,ident=record['id'])
                row_to_update.is_processed = True
                models.db.session.commit()
                response['pipelines_executed'].append({'pipeline': 'ingest_curated_mlb_teams', 'status': 'Success'})

            db_lib.add_curated_runner_movements_to_db(runner_movements_transformed_results['transformedResults'])
            response['pipelines_executed'].append({'pipeline': 'ingest_curated_mlb_runner_movements', 'status': 'Success'})

    return jsonify(response)

@etl_routes.route('/load_advanced_data', methods=['POST'])
def load_advanced_data():
    results = get_mlb_plays()
    response = {'status': 'success', 'results': results}

    return jsonify(response)