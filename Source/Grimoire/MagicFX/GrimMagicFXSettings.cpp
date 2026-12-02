#include "MagicFX/GrimMagicFXSettings.h"
#include "MagicFX/GrimMagicFXMath.h"

float UGrimMagicFXSettings::GetCircleVisualScale(const UObject* Definition)
{
	const UGrimMagicFXSettings* Settings = Get();
	if (!Definition || !Settings || Settings->CircleProperty.IsNone())
	{
		return 1.f;
	}
	const FIntProperty* Property = CastField<FIntProperty>(FindFProperty<FProperty>(Definition->GetClass(), Settings->CircleProperty));
	return Property ? GrimMagicFXMath::CalcCircleVisualScale(Property->GetPropertyValue_InContainer(Definition), Settings->CircleVisualScale) : 1.f;
}
