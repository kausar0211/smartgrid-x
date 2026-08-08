CREATE TABLE IF NOT EXISTS energy_demand (
    datetime      TIMESTAMPTZ  NOT NULL,
    demand_mw     FLOAT        NOT NULL,
    temperature   FLOAT,
    humidity      FLOAT,
    wind_speed    FLOAT,
    precipitation FLOAT,
    cloud_cover   FLOAT,
    PRIMARY KEY (datetime)
);

CREATE TABLE IF NOT EXISTS features (
    datetime                TIMESTAMPTZ  NOT NULL PRIMARY KEY,
    demand_mw               FLOAT        NOT NULL,
    overload_risk           SMALLINT     NOT NULL DEFAULT 0,
    hour                    SMALLINT,
    dayofweek               SMALLINT,
    month                   SMALLINT,
    quarter                 SMALLINT,
    dayofyear               SMALLINT,
    year                    SMALLINT,
    season                  SMALLINT,
    is_weekend              SMALLINT,
    hour_sin                FLOAT,
    hour_cos                FLOAT,
    dow_sin                 FLOAT,
    dow_cos                 FLOAT,
    month_sin               FLOAT,
    month_cos               FLOAT,
    dayofyear_sin           FLOAT,
    dayofyear_cos           FLOAT,
    evening_peak_weight     FLOAT,
    is_business_hours       SMALLINT,
    is_holiday              SMALLINT,
    is_pre_holiday          SMALLINT,
    is_post_holiday         SMALLINT,
    lag_1h                  FLOAT,
    lag_2h                  FLOAT,
    lag_3h                  FLOAT,
    lag_6h                  FLOAT,
    lag_12h                 FLOAT,
    lag_24h                 FLOAT,
    lag_48h                 FLOAT,
    lag_168h                FLOAT,
    lag_336h                FLOAT,
    rolling_mean_6h         FLOAT,
    rolling_std_6h          FLOAT,
    rolling_mean_24h        FLOAT,
    rolling_std_24h         FLOAT,
    rolling_mean_48h        FLOAT,
    rolling_std_48h         FLOAT,
    rolling_mean_168h       FLOAT,
    rolling_std_168h        FLOAT,
    rolling_max_24h         FLOAT,
    rolling_min_24h         FLOAT,
    demand_trend            FLOAT,
    temperature             FLOAT,
    humidity                FLOAT,
    wind_speed              FLOAT,
    precipitation           FLOAT,
    cloud_cover             FLOAT,
    temp_squared            FLOAT,
    cooling_deg_hours       FLOAT,
    heating_deg_hours       FLOAT,
    temp_discomfort         FLOAT,
    heat_index              FLOAT,
    temp_x_evening          FLOAT,
    is_extreme_heat         SMALLINT,
    is_extreme_cold         SMALLINT,
    temp_lag_1h             FLOAT,
    temp_lag_3h             FLOAT,
    temp_lag_6h             FLOAT,
    temp_lag_24h            FLOAT,
    temp_rolling_mean_24h   FLOAT,
    temp_rolling_max_24h    FLOAT,
    heatwave_flag           SMALLINT,
    temp_change_24h         FLOAT
);

CREATE TABLE IF NOT EXISTS predictions (
    id              BIGSERIAL    PRIMARY KEY,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    prediction_type VARCHAR(20)  NOT NULL,
    target_datetime TIMESTAMPTZ  NOT NULL,
    predicted_mw    FLOAT        NOT NULL,
    overload_prob   FLOAT        NOT NULL,
    model_version   VARCHAR(50)  NOT NULL,
    input_params    JSONB,
    shap_values     JSONB
);

CREATE TABLE IF NOT EXISTS simulation_sessions (
    id                  BIGSERIAL    PRIMARY KEY,
    created_at          TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    session_name        VARCHAR(200),
    temp_offset         FLOAT        NOT NULL DEFAULT 0,
    humidity_override   FLOAT,
    wind_override       FLOAT,
    heatwave_hours      INTEGER      NOT NULL DEFAULT 0,
    result_summary      JSONB
);

CREATE INDEX IF NOT EXISTS idx_features_datetime    ON features (datetime DESC);
CREATE INDEX IF NOT EXISTS idx_features_year_month  ON features (year, month);
CREATE INDEX IF NOT EXISTS idx_features_overload    ON features (overload_risk) WHERE overload_risk = 1;
CREATE INDEX IF NOT EXISTS idx_predictions_created  ON predictions (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_predictions_type     ON predictions (prediction_type);