from flask_sqlalchemy import SQLAlchemy
from flask_sqlalchemy.model import Model
from flask_sqlalchemy.track_modifications import models_committed
from sqlalchemy import PrimaryKeyConstraint
from sqlalchemy.dialects.postgresql import JSONB, JSON, TIMESTAMP, NUMERIC
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from datetime import datetime

class Base(DeclarativeBase):
  pass

db = SQLAlchemy(model_class=Base)
class RawAPIResponse(db.Model):
    __tablename__ = "api_response"
    __table_args__ = {'schema': 'baseball_raw'}
    _id:Mapped[int] = mapped_column(db.Integer, primary_key=True)
    topic:Mapped[str] = mapped_column(db.Text, nullable=False)
    endpoint: Mapped[str] = mapped_column(db.Text, nullable=False)
    params:Mapped[dict] = mapped_column(JSON, nullable=False)
    response:Mapped[dict] = mapped_column(JSONB)
    is_processed:Mapped[bool] = mapped_column(db.Boolean, nullable=False)
    ingestion_timestamp:Mapped[datetime] = mapped_column(db.TIMESTAMP, default=datetime.utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self._id,
            "topic": self.topic,
            "endpoint": self.endpoint,
            "response": self.response,
            "is_processed": self.is_processed,
            "ingestion_timestamp": self.ingestion_timestamp
        }


class CuratedTeam(db.Model):
    __tablename__ = "team"
    __table_args__ = {'schema': 'baseball_aluminum'}
    id: Mapped[int] = mapped_column(db.Integer, primary_key=True)
    team_url:Mapped[str] = mapped_column(db.Text, name="teamURL")
    team_name:Mapped[str] = db.Column(db.Text, name="teamName")
    team_location:Mapped[str] = db.Column(db.Text, name="teamLocation")
    short_name:Mapped[str] = db.Column(db.Text, name="shortName")
    team_abbreviation:Mapped[str] = db.Column(db.Text, name="teamAbbreviation")
    franchise_name:Mapped[str] = db.Column(db.Text, name="franchiseName")
    club_name:Mapped[str] = db.Column(db.Text, name="clubName")
    sport_id:Mapped[int] = db.Column(db.Integer, name="sportId")
    sport_name:Mapped[str] = db.Column(db.Text, name="sportName")
    sport_url:Mapped[str] = mapped_column(db.Integer, name="sportURL")
    venue_id:Mapped[int] = db.Column(db.Integer, name="venueId")
    venue_name:Mapped[str] = db.Column(db.Text, name="venueName")
    venue_url:Mapped[str] = db.Column(db.Text, name="venueURL")
    spring_venue_id:Mapped[int] = db.Column(db.Integer, name="springVenueId")
    spring_venue_url:Mapped[str] = db.Column(db.Text, name="springVenueURL")
    spring_league_id:Mapped[int] = db.Column(db.Integer, name="springLeagueId")
    spring_league_name:Mapped[str] = db.Column(db.Text, name="springLeagueName")
    spring_league_abbreviation:Mapped[str] = db.Column(db.Text, name="springLeagueAbbreviation")
    spring_league_url:Mapped[str] = db.Column(db.Text, name="springLeagueURL")
    league_id: Mapped[int] = db.Column(db.Integer, name="leagueId")
    league_name: Mapped[str] = db.Column(db.Text, name="leagueName")
    league_url: Mapped[str] = db.Column(db.Text, name="leagueURL")
    division_id: Mapped[int] = db.Column(db.Integer, name="divisionId")
    division_name: Mapped[str] = db.Column(db.Text, name="divisionName")
    division_url: Mapped[str] = db.Column(db.Text, name="divisionURL")
    season:Mapped[int] = db.Column(db.Integer, name="season")
    team_code:Mapped[str] = db.Column(db.Text, name="teamCode")
    file_code:Mapped[str] = db.Column(db.Text, name="fileCode")
    first_year_of_play:Mapped[int] = db.Column(db.Integer, name="firstYearOfPlay")
    all_star_status:Mapped[str] = mapped_column(db.VARCHAR(1), name="allStarStatus")
    is_active:Mapped[bool] = db.Column(db.Boolean, name="isActive")
    created_at:Mapped[datetime]= mapped_column(db.TIMESTAMP, default=datetime.now(), name="_createdAt")
    updated_at:Mapped[datetime] = mapped_column(db.TIMESTAMP, default=datetime.now(), name="_updatedAt")

class CuratedSchedule(db.Model):
    __tablename__ = "schedule"
    __table_args__ = {'schema': 'baseball_curated'}
    id = db.Column(db.Integer, primary_key=True)
    game_pk: Mapped[int] = mapped_column(db.INTEGER)
    game_date: Mapped[datetime] = mapped_column(db.DATE)
    game_date_time: Mapped[datetime] = mapped_column(TIMESTAMP)
    game_link: Mapped[str] = mapped_column(db.TEXT)
    is_tie: Mapped[bool] = db.Column(db.Boolean)
    is_double_header: Mapped[bool] = db.Column(db.Boolean)
    away_team_id: Mapped[int] = db.Column(db.Integer)
    away_team_score: Mapped[int] = mapped_column(db.INTEGER)
    away_team_is_winner: Mapped[bool] = db.Column(db.Boolean)
    away_team_is_split_squad: Mapped[bool] = db.Column(db.Boolean)
    away_team_win_pct: Mapped[float] = mapped_column(NUMERIC)
    away_team_wins: Mapped[int] = mapped_column(db.INTEGER)
    away_team_losses: Mapped[int] = mapped_column(db.INTEGER)
    away_team_series_number:Mapped[int] = mapped_column(db.INTEGER)
    home_team_id: Mapped[int] = db.Column(db.Integer)
    home_team_score: Mapped[int] = mapped_column(db.INTEGER)
    home_team_is_winner: Mapped[bool] = db.Column(db.Boolean)
    home_team_is_split_squad: Mapped[bool] = db.Column(db.Boolean)
    home_team_win_pct: Mapped[float] = mapped_column(NUMERIC)
    home_team_wins: Mapped[int] = mapped_column(db.INTEGER)
    home_team_losses: Mapped[int] = mapped_column(db.INTEGER)
    home_team_series_number:Mapped[int] = mapped_column(db.INTEGER)
    venue_id: Mapped[int] = db.Column(db.Integer)
    season: Mapped[int] = mapped_column(db.INTEGER)
    status_code: Mapped[int] = mapped_column(db.INTEGER)
    status_code_description: Mapped[int] = mapped_column(db.TEXT)
    game_time: Mapped[datetime] = mapped_column(db.TIMESTAMP)
    game_type: Mapped[str] = mapped_column(db.TEXT)
    official_date: Mapped[datetime] = mapped_column(TIMESTAMP)
    games_in_series: Mapped[int] = mapped_column(db.INTEGER)
    series_game_number: Mapped[int] = mapped_column(db.INTEGER)
    series_description: Mapped[str] = mapped_column(db.TEXT)
    _created_at_timestamp: Mapped[datetime] = mapped_column(db.DATE)
    _updated_at_timestamp: Mapped[datetime] = mapped_column(db.DATE)


class CuratedPlayer(db.Model):
    __tablename__ = "player"
    __table_args__ = {'schema': 'baseball_curated'}
    player_id = db.Column(db.Integer, primary_key=True)
    player_url: Mapped[str] = mapped_column(db.TEXT)
    is_active: Mapped[bool] = db.Column(db.Boolean)
    is_player: Mapped[bool] = db.Column(db.Boolean)
    gender: Mapped[str] = mapped_column(db.TEXT)
    height: Mapped[int] = mapped_column(db.INTEGER)
    weight: Mapped[int] = mapped_column(db.INTEGER)
    current_age: Mapped[int] = mapped_column(db.INTEGER)
    draft_year: Mapped[int] = mapped_column(db.INTEGER)
    mlb_debut_date: Mapped[datetime] = mapped_column(db.DATE)
    bat_side_code: Mapped[str] = mapped_column(db.TEXT)
    bat_side_description: Mapped[str] = mapped_column(db.TEXT)
    pitch_hand_code: Mapped[str] = mapped_column(db.TEXT)
    pitch_hand_description: Mapped[str] = mapped_column(db.TEXT)
    full_name: Mapped[str] = mapped_column(db.TEXT)
    last_name: Mapped[str] = mapped_column(db.TEXT)
    middle_name: Mapped[str] = mapped_column(db.TEXT)
    first_name: Mapped[str] = mapped_column(db.TEXT)
    nickname: Mapped[str] = mapped_column(db.TEXT)
    pronunciation: Mapped[str] = mapped_column(db.TEXT)
    birth_date: Mapped[datetime] = mapped_column(db.DATE)
    birth_city: Mapped[datetime] = mapped_column(db.TEXT)
    birth_state_province: Mapped[datetime] = mapped_column(db.TEXT)
    birth_country: Mapped[datetime] = mapped_column(db.TEXT)
    primary_position_code: Mapped[str] = mapped_column(db.TEXT)
    primary_position_name: Mapped[str] = mapped_column(db.TEXT)
    primary_position_type: Mapped[str] = mapped_column(db.TEXT)
    primary_position_abbreviation: Mapped[str] = mapped_column(db.TEXT)
    strike_zone_top: Mapped[float] = mapped_column(NUMERIC)
    strike_zone_bottom: Mapped[float] = mapped_column(NUMERIC)
    _created_at_timestamp: Mapped[datetime] = mapped_column(db.DATE)
    _updated_at_timestamp: Mapped[datetime] = mapped_column(db.DATE)


class CuratedPlayEvent(db.Model):
    __tablename__ = "play_event"
    __table_args__ = {'schema': 'baseball_curated'}
    play_event_id = db.Column(db.Integer,  primary_key=True)
    game_pk: Mapped[int] = mapped_column(db.INTEGER, nullable=False)    # required field
    at_bat_index: Mapped[int] =mapped_column(db.INTEGER, nullable=False)        # required field
    at_bat_play_event_index: Mapped[int]= mapped_column(db.Integer, nullable=False)    # required field
    play_id: Mapped[str] = mapped_column(db.TEXT)
    at_bat_pitch_number: Mapped[int] = mapped_column(db.INTEGER)
    batter_id: Mapped[int] = mapped_column(db.INTEGER)
    pitcher_id: Mapped[int] = mapped_column(db.INTEGER)
    inning: Mapped[int] = mapped_column(db.INTEGER)
    half_inning: Mapped[str] = mapped_column(db.TEXT)
    is_top_inning: Mapped[bool] = mapped_column(db.Boolean)
    at_bat_start_time: Mapped[datetime] = mapped_column(db.TIMESTAMP)
    at_bat_end_time: Mapped[datetime] = mapped_column(db.TIMESTAMP)
    at_bat_is_scoring_play: Mapped[bool] = mapped_column(db.Boolean)
    at_bat_has_review: Mapped[bool] = mapped_column(db.Boolean)
    at_bat_has_out: Mapped[bool] = mapped_column(db.Boolean)
    at_bat_is_complete: Mapped[bool] = mapped_column(db.Boolean)
    result_type: Mapped[str] = mapped_column(db.TEXT)
    result_event_type: Mapped[str] = mapped_column(db.TEXT)
    result_event: Mapped[str] = mapped_column(db.TEXT)
    result_event_description: Mapped[str] = mapped_column(db.TEXT)
    result_event_is_out: Mapped[bool] = mapped_column(db.Boolean)
    play_event_type: Mapped[str] = mapped_column(db.TEXT)
    play_call_code: Mapped[str] = mapped_column(db.TEXT)
    play_call_description: Mapped[str] = mapped_column(db.TEXT)
    pitch_type_code: Mapped[str] = mapped_column(db.TEXT)
    pitch_type_description: Mapped[str] = mapped_column(db.TEXT)
    play_event_is_out: Mapped[bool] = mapped_column(db.Boolean)
    play_event_is_ball: Mapped[bool] = mapped_column(db.Boolean)
    play_event_is_strike: Mapped[bool] = mapped_column(db.Boolean)
    play_event_is_in_play: Mapped[bool] = mapped_column(db.Boolean)
    play_event_description: Mapped[str] = mapped_column(db.TEXT)
    pitch_zone: Mapped[int] = mapped_column(db.INTEGER)
    pitch_break_spin_rate: Mapped[int] = mapped_column(db.INTEGER)
    pitch_break_angle: Mapped[float] = mapped_column(NUMERIC)
    pitch_break_vertical: Mapped[float] = mapped_column(NUMERIC)
    pitch_break_horizontal: Mapped[float] = mapped_column(NUMERIC)
    pitch_break_vertical_induced:Mapped[float] = mapped_column(NUMERIC)
    pitch_break_spin_direction: Mapped[int] = mapped_column(db.INTEGER)
    pitch_start_speed: Mapped[float] = mapped_column(NUMERIC)
    pitch_end_speed: Mapped[float] = mapped_column(NUMERIC)
    pitch_extension: Mapped[float] = mapped_column(NUMERIC)
    pitch_plate_time: Mapped[float] = mapped_column(NUMERIC)
    pitch_strike_zone_top: Mapped[str] = mapped_column(NUMERIC)
    pitch_strike_zone_bottom: Mapped[str] = mapped_column(NUMERIC)
    pitch_coordinates: Mapped[dict] = mapped_column(JSON)
    hit_hardness:Mapped[str] = mapped_column(db.TEXT)
    hit_location: Mapped[int] = mapped_column(db.INTEGER)
    hit_trajectory: Mapped[str] = mapped_column(db.TEXT)
    hit_coordinates: Mapped[dict] = mapped_column(JSON)
    hit_launch_angle: Mapped[float] = mapped_column(NUMERIC)
    hit_launch_speed: Mapped[float] = mapped_column(NUMERIC)
    hit_total_distance: Mapped[float] = mapped_column(NUMERIC)
    runners: Mapped[dict] = mapped_column(JSON)
    play_start_time: Mapped[datetime] = mapped_column(TIMESTAMP)
    play_end_time: Mapped[datetime] = mapped_column(TIMESTAMP)
    result_rbi: Mapped[int] = mapped_column(db.INTEGER)
    result_away_score: Mapped[int] = mapped_column(db.INTEGER)
    result_home_score: Mapped[int] = mapped_column(db.INTEGER)
    _updated_at_timestamp: Mapped[datetime] = mapped_column(TIMESTAMP)

    def to_dict(self) -> dict:
        return {
            "id": self.play_event_id,
            "game_pk": self.game_pk,
            "at_bat_index": self.at_bat_index,
            "at_bat_pitch_number": self.at_bat_pitch_number,
            "inning": self.inning,
            "half_inning": self.half_inning,
            "batter_id": self.batter_id,
            "pitcher_id": self.pitcher_id,
            "play_event_type": self.play_event_type,
            "play_call_code": self.play_call_code,
            "play_call_description": self.play_call_description,
            "pitch_type_code": self.pitch_type_code,
            "pitch_type_description": self.pitch_type_description,
            "result_event_is_out": self.result_event_is_out,
            "play_event_is_ball": self.play_event_is_ball,
            "play_event_is_strike": self.play_event_is_strike,
            "play_event_is_in_play": self.play_event_is_in_play,
            "play_event_is_out": self.play_event_is_out,
            "at_bat_is_scoring_play": self.at_bat_is_scoring_play,
            "pitch_start_speed": self.pitch_start_speed,
            "pitch_end_speed": self.pitch_end_speed,
            "pitch_coordinates": self.pitch_coordinates,
            "hit_launch_angle": self.hit_launch_angle,
            "hit_launch_speed": self.hit_launch_speed,
            "hit_total_distance": self.hit_total_distance,
            "rbis": self.result_rbi
        }

class CuratedRunnerMovement(db.Model):
    __tablename__ = "runner_movement"
    __table_args__ = {'schema': 'baseball_curated'}
    runner_movement_id = db.Column(db.Integer, primary_key=True)
    play_index = db.Column(db.Integer)
    game_pk: Mapped[int] = mapped_column(db.INTEGER)
    at_bat_index = db.Column(db.Integer)
    runner_id: Mapped[int] = mapped_column(db.INTEGER)
    responsible_pitcher: Mapped[dict] = mapped_column(JSON)
    event_type: Mapped[str] = mapped_column(db.TEXT)
    event_name: Mapped[str] = mapped_column(db.TEXT)
    movement_reason: Mapped[str] = mapped_column(db.TEXT)
    movement_origin_base: Mapped[str] = mapped_column(db.TEXT)
    movement_start_base: Mapped[str] = mapped_column(db.TEXT)
    movement_end_base: Mapped[str] = mapped_column(db.TEXT)
    movement_out_base: Mapped[str] = mapped_column(db.TEXT)
    movement_out_number: Mapped[int] = mapped_column(db.INTEGER)
    is_out: Mapped[bool] = mapped_column(db.Boolean)
    is_scoring_event: Mapped[bool] = mapped_column(db.Boolean)
    is_earned:Mapped[bool] = mapped_column(db.Boolean)
    is_team_unearned: Mapped[bool] = mapped_column(db.Boolean)
    is_rbi: Mapped[bool] = mapped_column(db.Boolean)
    _created_at_timestamp: Mapped[datetime] = mapped_column(TIMESTAMP, default=db.func.current_timestamp())
    _updated_at_timestamp: Mapped[datetime] = mapped_column(TIMESTAMP)






