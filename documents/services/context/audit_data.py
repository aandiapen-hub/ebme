from django.urls import reverse
from urllib.parse import urlencode

from .context import BaseDocumentContextBuilder
from .context_action import(
    Action,
    MatchedGroup,
    MatchedItem,
)
from assets.models import (
    Tblmodel,
    Tblassets,
    AssetView,
)

from audits.models import AuditItem

def temp_group_params(temp_group_id):
    return urlencode({'temp_group_id': temp_group_id})


def get_fully_matched_asset(data, temp_group_id=None):
    query_params = temp_group_params(temp_group_id)
    asset_id = data.get("asset", {}).get("asset_id")
    items = [] 
    asset = Tblassets.objects.filter(pk=asset_id).first()
    if asset:
        audit_item = asset.audit_items.first()
    else:
        audit_item = None

    if audit_item:
        actions = []
        actions.append(
            Action(
                label='Review Item',
                enabled=True,
                url=f"{reverse("audits:audit_item_detail", kwargs={'pk':audit_item.pk})}?{query_params}",
                color='primary'
            )
        )
        items += [ MatchedItem(
            item_type='Asset',
            title=f"{asset}",
            description=f'{asset.modelid}-{asset.serialnumber}',
            obj=asset,
            actions=actions
        ) ]
    return items 

def get_partially_matched_asset(data, temp_group_id=None):
    query_params = temp_group_params(temp_group_id)
    items = []

    asset_id = data.get("asset", {}).get("asset_id")
    serial = data.get("asset", {}).get("serialnumber")
    search_text = data.get("search_text")
    asset_ids = data.get("asset", {}).get("assets", [])
    # remove fully matched asset from partially matched list
    asset_ids = [x for x in asset_ids if x != asset_id]

    if asset_ids:
        assets = Tblassets.objects.filter(pk__in=asset_ids)
        for asset in assets:
            audit_item = asset.audit_items.first()
            actions = []
            if audit_item:
                actions.append(
                    Action(
                        label='Review Item',
                        enabled=True,
                        url=f"{reverse("audits:audit_item_detail", kwargs={'pk':audit_item.pk})}?{query_params}",
                        color='primary'
                    )
                )
            items += [ MatchedItem(
                item_type='Asset',
                title=f"{asset}",
                description=f'{asset.modelid}-{asset.serialnumber}',
                obj=asset,
                actions=actions
            ) ]



    searches = {}
    if serial:
        searches['serialnumber'] = {
            'name':'Serial Number',
            'url':reverse('assets:assets_list')+f"?serialnumber__icontains={serial or search_text}",
            'count': AssetView.objects.filter(serialnumber__icontains=search_text).count()
        }
    if search_text:
        searches['search_asset_assetid'] = {
            'name':'Assets - Asset No.',
            'url':reverse('assets:assets_list')+f"?assetid__icontains={search_text}",
            'count': AssetView.objects.filter(assetid__icontains=search_text).count()
        }
        searches['search_asset_serialnumber'] = {
            'name':'Assets - SN',
            'url':reverse('assets:assets_list')+f"?serialnumber__icontains={search_text}",
            'count': AssetView.objects.filter(serialnumber__icontains=search_text).count()
        }


        actions = []
        for item in searches.values():
            color = 'primary'

            if item['count'] == 0:
                color = 'secondary'

            actions.append(
                Action(
                    label=item['name'],
                    enabled=True,
                    url=item['url'],
                    color=color,
                    count=item['count']
                )
            )
        items += [ MatchedItem(
            item_type='Search',
            title='Assets and Job Searches',
            description='',
            obj=None,
            actions=actions
        ) ]

    return items

def get_audit_item(data, temp_group_id=None):
    query_params = temp_group_params(temp_group_id)
    items = []

    asset_id = data.get("asset", {}).get("asset_id")
    serial = data.get("asset", {}).get("serialnumber")
    search_text = data.get("search_text")
    asset_ids = data.get("asset", {}).get("assets", [])
    # remove fully matched asset from partially matched list
    asset_ids = [x for x in asset_ids if x != asset_id]

    searches = {}
    if serial or search_text:
        searches['serial_serialnumber'] = {
            'name':'Audit Item - Serial Number',
            'url':reverse('audits:audit_item_list')+f"?original_serial_number__icontains={serial or search_text}",
            'count': AuditItem.objects.filter(original_serial_number__icontains=search_text).count()
        }
    if search_text:
        searches['search_text_assetid'] = {
            'name':'Audit Item - Asset No.',
            'url':reverse('audits:audit_item_list')+f"?original_asset_number__icontains={search_text}",
            'count': AuditItem.objects.filter(original_asset_number__icontains=search_text).count()
        }


        actions = []
        for item in searches.values():
            color = 'primary'

            if item['count'] == 0:
                color = 'secondary'

            actions.append(
                Action(
                    label=item['name'],
                    enabled=True,
                    url=item['url'],
                    color=color,
                    count=item['count']
                )
            )
        items += [ MatchedItem(
            item_type='Search',
            title='Assets and Job Searches',
            description='',
            obj=None,
            actions=actions
        ) ]

    return items

def get_create_audit_item(data, audit_location_id, temp_group_id=None):
    query_params = temp_group_params(temp_group_id)
    items = []

    asset_data = data.get("asset", {})
    model_id = bool(asset_data.get("model_id"))
    gtin = data.get("gtin", {}).get("add_gtin", None)


    if asset_data.get('create_asset'):

        action = Action(
                label='Suggest New Asset',
                enabled=True,
            url=f"{reverse("audits:new_asset_create", kwargs={'pk': audit_location_id})}?{query_params}",
                color='warning'
            )
        items += [ MatchedItem(
            item_type='Asset',
            title="Suggest New Asset",
            description='Suggest New item',
            obj=None,
            actions=[action]
        ) ]
    return items


class AuditDataContext(
    BaseDocumentContextBuilder
):


    def template_name(self):
       return 'documents/document_processor/asset_data.html' 

    def get_extra_context(self):
        temp_group = self.get_temp_group_id

        exact_match_group = MatchedGroup(
            title='Exact Matches',
            confidence='Full',
            items=[],
            color='success')
        exact_match_group.items += get_fully_matched_asset(
            self.resolved_data,  self.get_temp_group_id
        )

        suggested_actions = MatchedGroup(
            title='Recommended Actions',
            confidence='Full',
            items=[],
            color='primary')
 
        suggested_actions.items += get_create_audit_item(
                self.resolved_data,  audit_location_id=self.temp_group.audit_location.pk, temp_group_id=temp_group
        )

        partial_matches = MatchedGroup(
            title='Partial Matches (matched on serial number only)',
            confidence='partial',
            items=[],
            color='secondary')

        partial_matches.items += get_partially_matched_asset(
                self.resolved_data,  temp_group
        )
        partial_matches.items += get_audit_item(
                self.resolved_data,  temp_group
        )

        return {
            'groups': [
                suggested_actions,
                exact_match_group,
                partial_matches,
            ]}


