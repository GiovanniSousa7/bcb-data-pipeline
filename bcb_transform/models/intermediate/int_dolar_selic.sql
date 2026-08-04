with dolar as (

    select * from {{ ref('stg_dolar') }}

),

selic as (

    select * from {{ ref('stg_selic') }}

),

unido as (

    select
        dolar.data_referencia,
        dolar.dolar_venda,
        selic.selic_taxa

    from dolar
    left join selic
        on dolar.data_referencia = selic.data_referencia

)

select * from unido
