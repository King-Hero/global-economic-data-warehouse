select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
    



select canonical_code
from "gedw"."marts_marts"."mart_annual_snapshot"
where canonical_code is null



      
    ) dbt_internal_test