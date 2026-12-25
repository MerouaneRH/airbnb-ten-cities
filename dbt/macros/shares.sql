{# Share of the rows that meet a condition, among the rows that meet another one #}
{% macro share(condition, among="true") -%}
    round(
        count_if(({{ condition }}) and ({{ among }})) / nullif(count_if({{ among }}), 0),
        4
    )
{%- endmacro %}

{# One definition of the measures, whatever the grain: city or neighbourhood #}
{% macro host_measures() -%}
    count(*) as listings,
    count_if(is_open) as open_listings,
    count_if(is_active) as active_listings,
    {{ share("host_group = '10 or more'") }} as share_large_hosts,
    {{ share("host_group = '10 or more'", among="is_open") }} as share_large_hosts_open,
    {{ share("host_group = '10 or more'", among="is_active") }} as share_large_hosts_active,
    {{ share("host_group <> '1'") }} as share_several_listings,
    {{ share("host_group <> '1'", among="is_open") }} as share_several_listings_open,
    max(host_listings) as largest_host_listings
{%- endmacro %}
