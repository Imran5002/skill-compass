"""Dagster: the same steps as assets, with a partition for every source file.

A sensor looks once a day whether the agency has published a new quarter. If so, it adds the partition and loads it.
"""
import json
import os

import dagster as dg

from . import download as dl
from .cli import periods_from
from .export import export, export_open
from .extract import extract
from .live import refresh
from .warehouse import build

periods = dg.DynamicPartitionsDefinition(name="period")
RETRY = dg.RetryPolicy(max_retries=3, delay=60, backoff=dg.Backoff.EXPONENTIAL)


@dg.asset(partitions_def=periods, retry_policy=RETRY, group_name="history", description="One zip of job ads from the Swedish employment agency")
def job_ad_file(context: dg.AssetExecutionContext) -> dg.MaterializeResult:
    return dg.MaterializeResult(metadata=dl.download(context.partition_key))


@dg.asset(partitions_def=periods, deps=[job_ad_file], group_name="history", pool="cpu",
          description="Skills, role and AI talk for every ad. Personal data stays behind")
def ads(context: dg.AssetExecutionContext) -> dg.MaterializeResult:
    return dg.MaterializeResult(metadata=extract(context.partition_key))


@dg.asset(retry_policy=RETRY, group_name="live", description="Ads open right now, kept up to date with the change stream")
def live_ads() -> dg.MaterializeResult:
    return dg.MaterializeResult(metadata=refresh())


@dg.asset(deps=[dg.AssetDep(ads, partition_mapping=dg.AllPartitionMapping()), live_ads], group_name="marts", description="dbt models and tests on DuckDB")
def warehouse() -> None:
    build()


@dg.asset(deps=[warehouse], group_name="marts", description="Files behind the dashboard")
def dashboard() -> dg.MaterializeResult:
    return dg.MaterializeResult(metadata=export() | export_open())


load_period = dg.define_asset_job("load_period", selection=[job_ad_file, ads], partitions_def=periods)
daily = dg.define_asset_job("daily", selection=[live_ads, warehouse, dashboard])


@dg.sensor(job=load_period, minimum_interval_seconds=24 * 3600, default_status=dg.DefaultSensorStatus.STOPPED)
def new_periods(context: dg.SensorEvaluationContext) -> dg.SensorResult:
    known = set(context.instance.get_dynamic_partitions("period"))
    new = [p for p in periods_from(os.environ.get("COMPASS_PERIODS", "all")) if p not in known]
    return dg.SensorResult(run_requests=[dg.RunRequest(run_key=p, partition_key=p) for p in new],
                           dynamic_partitions_requests=[periods.build_add_request(new)] if new else [], cursor=json.dumps(sorted(known | set(new))))


defs = dg.Definitions(
    assets=[job_ad_file, ads, live_ads, warehouse, dashboard], jobs=[load_period, daily], sensors=[new_periods],
    schedules=[dg.ScheduleDefinition(job=daily, cron_schedule="30 6 * * *", execution_timezone="Europe/Stockholm")],
)
