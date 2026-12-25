{% macro neighbourhood_key() -%}
    concat_ws('|', city, neighbourhood_group, neighbourhood)
{%- endmacro %}
