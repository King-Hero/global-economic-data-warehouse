
    
    

with all_values as (

    select
        source_name as value_field,
        count(*) as n_records

    from "gedw"."marts_marts"."mart_annual_snapshot"
    group by source_name

)

select *
from all_values
where value_field not in (
    'world_bank','imf','fred'
)


