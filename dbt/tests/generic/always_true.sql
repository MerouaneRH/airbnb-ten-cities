{% test always_true(model, condition) %}
select *
from {{ model }}
where ({{ condition }}) is not true
{% endtest %}
