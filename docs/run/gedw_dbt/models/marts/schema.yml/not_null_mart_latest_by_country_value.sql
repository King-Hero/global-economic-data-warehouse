select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
    



select value
from "gedw"."marts_marts"."mart_latest_by_country"
where value is null



      
    ) dbt_internal_test