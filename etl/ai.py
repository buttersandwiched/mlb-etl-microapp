from flask import session
from sqlalchemy import text
import pandas as pd
from etl import db


def get_mlb_plays(game_pk:int=None, batter_id:int=None, pitcher_id:int=None) ->int:
    conn = db_lib.connect_db()
    play_query = text('''
                 SELECT *
                 FROM baseball_curated.v_player
                 ''')
    play_df = pd.read_sql(play_query, conn)

    schedule_query = text('''
                            select 
                                game_pk,
                                max(game_date)       as game_date,
                                max(venue_id)        as venue_id,
                                max(s.season)        as season,
                                max(away_team_id)    as away_team_id,
                                max(home_team_id)    as home_team_id,
                                max(away_team_score) as away_team_score,
                                max(home_team_score) as home_team_score,
                                max(t2."teamName")   as home_team,
                                max(t."teamName")    as away_team
                            from baseball_curated.schedule s
                                inner join baseball_platinum.team t on s.away_team_id = t."teamId"
                                inner join baseball_platinum.team t2 on s.home_team_id = t2."teamId"
                            where s.game_type = 'R' --Regular Season
                            group by game_pk
                                ''')
    schedule_df = pd.read_sql(schedule_query, conn)
    game_plays_df = pd.merge(schedule_df, play_df, on='game_pk', how='inner')
    pitch_types_encoded = pd.get_dummies(game_plays_df, columns=['pitch_type_description'], prefix='is')
    pitch_coords_flattened = game_plays_df['pitch_coordinates'].apply(pd.Series).add_prefix('pitch_coord_')
    hit_coords_flattened = game_plays_df['hit_coordinates'].apply(pd.Series).add_prefix('hit_coord_')
    play_data_expanded_df = pd.concat([pitch_types_encoded, hit_coords_flattened, pitch_coords_flattened], axis=1)
    play_data_expanded_df.drop(columns=['hit_coordinates', 'pitch_coordinates'], inplace=True)

    #play_data_expanded= pd.concat([pitch_types_encoded.drop(['pitch_coordinates'], axis=1),
    #                                pitch_data['pitch_coordinates'].apply(pd.Series).add_prefix('pitch_coord_')],
    #                               axis=1)
    results = play_data_expanded_df.to_sql('play_features', conn, schema='baseball_models', if_exists='replace', index=False)

    return results
