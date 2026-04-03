select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
    



select iso3
from "gedw"."marts_marts"."mart_latest_by_country"
where iso3 is null



      
    ) dbt_internal_test