"""
Metrics abstraction currently making Prometheus scraped endpoint data
"""
from prometheus_client import Counter, Gauge
import time
from typing import Dict, List
from pydantic_core import core_schema

example_message = {"type": "counter",
                   "name": "example1",
                   "description": "showing with optional value of 42",
                   "value": 42}

example_message = {"type": "counter",
                   "name": "example1",
                   "description": "showing optional labels AND optional value of 42",
                   "labels": {"some_label": "87666", "other_label": "876", "another_label_etc": "some_value_etc"},
                   "value": 42}

example_message = {"type": "counter",
                   "name": "example2",
                   "description": "showing use of default inc of 1"}


class MetricsWrapper:
    def __init__(self, service_name: str, is_mock: bool=False):
        self.counters = {}
        self.service_name = service_name
        self.gauges = {}
        self.is_mock = is_mock
        
    def clear_counters(self):
        """
            this is to get clean metrics on each run, when we end up with multiple 
            overlapping runs we will move to another idea
        """
        if self.is_mock:
            return
        for k, metric in self.counters.items():
            try:
                print(f"resetting {k}")
                metric.reset()
            except Exception as e:
                print("expected when counter has labels", e)
            try:
                print(f"clearing {k}")
                metric.clear()
            except Exception as e:
                print("expected when counter does not have labels", e)
        for k, metric in self.gauges.items():
            try:
                print(f"resetting {k}")
                metric.reset()
            except Exception as e:
                print("expected when gauge has labels", e)
            try:
                print(f"clearing {k}")
                metric.clear()
            except Exception as e:
                print("expected when gauge does not have labels", e)
            
            
    def emit(self, msg: Dict):
        if self.is_mock:
            return
        try:
            if msg['type'] == "counter":
                c = self.counters.get(msg['name'], "missing")
                if c == "missing":
                    c = Counter(f"{self.service_name}_{msg['name']}", msg['description'], list(msg.get('labels', {}).keys()))

                if 'labels' in msg:
                    c.labels(*list(msg.get('labels', {}).values())).inc(msg.get('value', 1))
                else:
                    c.inc(msg.get('value', 1))

                self.counters[msg['name']] = c
            elif msg["type"] == "gauge":
                label_names = list(msg.get("labels", {}).keys())
                c = self.gauges.get(msg["name"], None)

                if c is None:
                    c = Gauge(
                        f"{self.service_name}_{msg['name']}",
                        msg["description"],
                        labelnames=label_names,
                    )
                    self.gauges[msg["name"]] = c
                elif label_names != list(c._labelnames):
                    raise ValueError(f"Inconsistent label names for gauge {msg['name']}")

                if label_names:
                    c.labels(*[msg["labels"][name] for name in label_names]).set(
                        msg.get("value", 1)
                    )
                else:
                    c.set(msg.get("value", 1))

                self.gauges[msg['name']] = c
        except Exception as e:
            print(e)
        

    def get_counter_message(self, name, description, value=1):
        return {"type": "counter",
                "name": name,
                "description": description,
                "value" : value}



    def get_counter_message_labeler(self, name, description):
        # call the function with a map of labels.
        # the labels NAMES must be the same for all calls to the same counter
        def labeler(labels, value=1):
            return {"type": "counter",
                    "name": name,
                    "description": description,
                    "labels": labels,
                    "value" : value}

        return labeler


    def get_gauge_func(self, name, description):
        def gauge_takes_value(value):
            return {"type": "gauge",
                    "name": name,
                    "description": description,
                    "value" : value}
        return gauge_takes_value

    def get_gauge_labeler_func(self, name, description):
        def gauge_labeler(labels, value):
            return {"type": "gauge",
                    "name": name,
                    "description": description,
                    "labels": labels,
                    "value" : value}
        return gauge_labeler


    def get_metric_label(self, location=None, exception=None):
      
        reported_exception = "none"

        if location is None:
            location = self.service_name

        if exception != None:
            reported_exception = f"{repr(exception)}{getattr(exception, 'message', 'no_message')}"

        return {"location" : location, "exception": reported_exception}

    @classmethod
    def __get_pydantic_core_schema__(cls, source_type, handler):
        return core_schema.no_info_after_validator_function(
            cls,
            core_schema.str_schema()
        )

